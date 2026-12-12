"""Fail-closed, deterministic overlay for the audited 699dd65 package."""
from __future__ import annotations
import argparse
import ast
import hashlib
import inspect
from pathlib import Path

BASE_HASHES = {
    '__init__.py': 'ec50a8cabfaa5ef721d9a26596ef65a483caf86fd3ade8235aab66bd186c35ce',
    'terminus_2.py': '249e658fa32d5dd460c7f6c3d453e685ec5fe2d8545212a95d408a518db720c5',
    'tmux_session.py': '438fa95245b288348de1cdc56b959258b7888c401526f4051f5527b24b650d0c',
}


def replace_once(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise ValueError('anchor absent or ambiguous: ' + anchor[:80])
    return source.replace(anchor, replacement, 1)


def replace_method(source, name, replacement):
    nodes = [n for n in ast.walk(ast.parse(source)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name]
    if len(nodes) != 1:
        raise ValueError('method anchor absent or ambiguous: ' + name)
    n = nodes[0]
    lines = source.splitlines(keepends=True)
    return replace_once(source, ''.join(lines[n.lineno-1:n.end_lineno]), replacement)



def _wrap_apt_mirror_command(install_command: str, package_manager: str | None) -> str:
    """Temporarily substitute apt origins inside a container-only subshell."""
    import os
    import re
    import shlex

    mirror = os.environ.get('RRSI_APT_MIRROR', '')
    if package_manager != 'apt-get' or not re.fullmatch(r'[A-Za-z0-9.-]+', mirror):
        return install_command
    original = shlex.quote(install_command)
    # A separate shell isolates original-command exits and preserves && semantics.
    wrapped = r'''(
prism_backup=$(mktemp -d) || exit 1
prism_ready=0
prism_restore() {
    [ "$prism_ready" = 1 ] || return 0
    rm -rf -- /etc/apt/sources.list /etc/apt/sources.list.d || return 1
    for prism_name in sources.list sources.list.d; do
        if [ -e "$prism_backup/$prism_name" ] || [ -L "$prism_backup/$prism_name" ]; then
            cp -a -- "$prism_backup/$prism_name" /etc/apt/ || return 1
        fi
    done
}
prism_cleanup() {
    prism_status=$?
    trap - EXIT
    prism_restore || prism_status=1
    rm -rf -- "$prism_backup" || prism_status=1
    exit "$prism_status"
}
trap prism_cleanup EXIT
for prism_name in sources.list sources.list.d; do
    if [ -e "/etc/apt/$prism_name" ] || [ -L "/etc/apt/$prism_name" ]; then
        cp -a -- "/etc/apt/$prism_name" "$prism_backup/" || exit 1
    fi
done
prism_ready=1
prism_rewrite() {
    for prism_path in /etc/apt/sources.list /etc/apt/sources.list.d; do
        if [ -e "$prism_path" ]; then
            find "$prism_path" -type f -exec sed -i -E \
                's@https?://(deb|security)\.debian\.org([/:[:space:]]|$)@http://__MIRROR__\2@g; s@https?://(archive|security)\.ubuntu\.com([/:[:space:]]|$)@http://__MIRROR__\2@g' {} + || return 1
        fi
    done
}
if prism_rewrite && sh -c __ORIGINAL__; then
    exit 0
else
    prism_restore || exit 1
    sh -c __ORIGINAL__
    exit $?
fi
)
'''.replace('__MIRROR__', mirror).replace('__ORIGINAL__', original)
    if os.environ.get('RRSI_PERSIST_MIRRORS') == '1':
        wrapped = wrapped.replace('    prism_restore || prism_status=1\n', '')
        # Keep original sources across early configuration and subsequent install.
        wrapped = wrapped.replace('prism_backup=$(mktemp -d) || exit 1',
            'prism_backup=/tmp/rrsi-routea-apt-backup\n'
            'if [ ! -d "$prism_backup" ]; then\n'
            '    mkdir -m 700 "$prism_backup" || exit 1\n'
            'fi')
        wrapped = wrapped.replace('for prism_name in sources.list sources.list.d; do\n    if',
            'if [ ! -f "$prism_backup/ready" ]; then\n'
            'for prism_name in sources.list sources.list.d; do\n    if', 1)
        wrapped = wrapped.replace('done\nprism_ready=1',
            'done\ntouch "$prism_backup/ready"\nfi\nprism_ready=1')
        wrapped = wrapped.replace('    rm -rf -- "$prism_backup" || prism_status=1\n', '')
        wrapped = _persistent_pip_command() + wrapped
    return wrapped


def _persistent_pip_command():
    import os
    import re
    import shlex
    url = os.environ.get('RRSI_PIP_MIRROR', '')
    if os.environ.get('RRSI_PERSIST_MIRRORS') != '1' or not re.fullmatch(r'https://[A-Za-z0-9.-]+/[A-Za-z0-9._/-]+', url):
        return ''
    host = url.split('/')[2]
    content = f'[global]\nindex-url = {url}\ntrusted-host = {host}\ntimeout = 120\nretries = 5\n'
    return 'printf %s ' + shlex.quote(content) + ' > /etc/pip.conf || exit 1\n'


def _persistent_mirror_command():
    import os
    if os.environ.get('RRSI_PERSIST_MIRRORS') != '1':
        return ''
    wrapped = _wrap_apt_mirror_command(':', 'apt-get')
    return _persistent_pip_command() if wrapped == ':' else wrapped



def transform(name, source, env_only=False):
    if name == '__init__.py':
        return source
    if name == 'tmux_session.py':
        if not env_only:
            source = replace_method(source, '_find_new_content',
            '    async def _find_new_content(self, current_buffer: str) -> str | None:\n'
            '        return prefix_only_find_new_content(self._previous_buffer, current_buffer)\n')
        anchor = ('                result = await self.environment.exec(\n'
                  '                    command=install_command,\n'
                  '                    user="root",\n'
                  '                    timeout_sec=self._TOOL_INSTALL_TIMEOUT_SEC,\n'
                  '                )\n')
        source = replace_once(source, anchor,
            '                install_command = _wrap_apt_mirror_command(\n'
            '                    install_command, system_info["package_manager"]\n'
            '                )\n' + anchor)
        source = replace_once(source, "        # Check what's already installed\n",
            '        mirror_command = _persistent_mirror_command()\n'
            '        if mirror_command:\n'
            '            mirror_result = await self.environment.exec(\n'
            '                command=mirror_command, user="root", timeout_sec=30)\n'
            '            if mirror_result.return_code != 0:\n'
            '                raise RuntimeError("Persistent mirror configuration failed")\n'
            "        # Check what's already installed\n")
        if not env_only:
            source += '\nfrom .prism_modules import prefix_only_find_new_content\n'
        return source + '\n' + '\n'.join(inspect.getsource(f) for f in
            (_wrap_apt_mirror_command, _persistent_pip_command, _persistent_mirror_command))
    source = replace_once(source, 'from .tmux_session import TmuxSession\n',
        'from .tmux_session import TmuxSession\nfrom .prism_modules import PrismRuntime, conditional_limit_output\n')
    source = replace_method(source, '_limit_output_length',
        '    def _limit_output_length(self, output: str, max_bytes: int = 10000) -> str:\n'
        '        prism = getattr(self, "_prism", None)\n'
        '        if prism is None:\n'
        '            return conditional_limit_output(output, max_bytes)\n'
        '        return prism.limit(output, max_bytes, self._n_episodes)\n')
    source = replace_once(source, '        self._reset_per_run_state()\n',
        '        self._reset_per_run_state()\n'
        '        self._prism = PrismRuntime(instruction, self.logs_dir, getattr(self, "_prism", None))\n')
    source = replace_once(source, '        initial_prompt = self._prompt_template.format(\n',
        '        prism_hint = self._prism.take_hint()\n'
        '        if prism_hint:\n'
        '            augmented_instruction += "\\n\\n" + prism_hint\n\n'
        '        initial_prompt = self._prompt_template.format(\n')
    source = replace_once(source, '                # For error cases, we still want to record the step\n',
        '                prism_notice = self._prism.after_turn(\n'
        '                    prompt, "", chat.total_input_tokens + chat.total_output_tokens,\n'
        '                    self._n_episodes,\n'
        '                )\n'
        '                if prism_notice:\n'
        '                    prompt += "\\n\\n" + prism_notice\n'
        '                # For error cases, we still want to record the step\n')
    # Add notices AFTER the last output truncation so they cannot be cut off.
    source = replace_once(source, '            # Record the step in trajectory\n',
        '            prism_notice = self._prism.after_turn(\n'
        '                terminal_output, "\\n".join(cmd.keystrokes for cmd in commands),\n'
        '                chat.total_input_tokens + chat.total_output_tokens, self._n_episodes,\n'
        '            )\n'
        '            if prism_notice:\n'
        '                observation += "\\n\\n" + prism_notice\n\n'
        '            # Record the step in trajectory\n')
    return source


def apply_overlay(target, *, check=False, env_only=False):
    target = Path(target).resolve()
    if (target / 'third_party/harbor_terminus2').is_dir():
        target = target / 'third_party/harbor_terminus2'
    # Defense even when manually invoked, independent of the future runner.
    if target == Path('<REMOTE_WORKSPACE>/rrsi/third_party/harbor_terminus2').resolve():
        raise ValueError('refusing to patch protected main checkout')
    own = Path(__file__).resolve().parent
    module = (own / 'prism_modules.py').read_text(encoding='utf-8-sig')
    prepared = {}
    for name, expected in BASE_HASHES.items():
        if env_only and name != "tmux_session.py":
            if hashlib.sha256((target/name).read_bytes()).hexdigest() != expected:
                raise ValueError("env-only requires unchanged Base logic")
            continue
        p = target / name
        if p.is_symlink():
            raise ValueError('refusing symlink: ' + name)
        source = p.read_text(encoding='utf-8')
        if hashlib.sha256(source.encode()).hexdigest() == expected:
            prepared[name] = transform(name, source, env_only=env_only)
        else:
            # Exact generated bytes only, never accept a marker as proof of correctness.
            fixture = own / 'anchors' / name
            base = fixture.read_text(encoding='utf-8')
            if hashlib.sha256(base.encode()).hexdigest() != expected:
                raise ValueError('corrupt anchor fixture: ' + name)
            patched = transform(name, base, env_only=env_only)
            if source != patched:
                raise ValueError('unsupported source drift: ' + name)
            prepared[name] = patched
    module_path = target / 'prism_modules.py'
    if env_only and module_path.exists():
        raise ValueError('env-only refuses existing Prism module')
    if module_path.is_symlink() or (module_path.exists() and module_path.read_text(encoding='utf-8-sig') != module):
        raise ValueError('existing Prism module differs; refusing overwrite')
    if not env_only:
        prepared['prism_modules.py'] = module
    # Compile all package Python, not just changed methods; no pyc writes in check mode.
    for p in target.rglob('*.py'):
        compile(prepared.get(p.name, p.read_text(encoding='utf-8-sig')), str(p), 'exec')
    for name, source in prepared.items():
        compile(source, str(target / name), 'exec')
    if not check:
        for name, source in prepared.items():
            p = target / name
            if not p.exists() or p.read_bytes() != source.encode():
                p.write_bytes(source.encode())
    return sorted(prepared)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--env-only', action='store_true')
    args = parser.parse_args()
    print(('CHECKED ' if args.check else 'APPLIED ') + ', '.join(apply_overlay(args.target, check=args.check, env_only=args.env_only)))


if __name__ == '__main__':
    main()
