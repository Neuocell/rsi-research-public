#!/usr/bin/env bash
# Source this file: source scripts/use_provider.sh provider_a [--fallback]
# Explicit --fallback permits credential-availability fallback; no live probe.
_rrsi_use_provider() {
    local requested="${1:-provider_a}" fallback="${2:-}" envfile="$HOME/.config/rrsi/providers.env"
    local selected key base old_xtrace=0
    case "$requested" in provider_a|provider_c) ;; *) printf '%s\n' 'Usage: source use_provider.sh provider_a|provider_c [--fallback]' >&2; return 2;; esac
    case "$fallback" in ''|--fallback) ;; *) return 2;; esac
    # Do not expose credentials through an inherited shell trace.
    case "$-" in *x*) old_xtrace=1; set +x;; esac
    if [[ ! -f "$envfile" ]]; then
        printf '%s\n' 'Missing ~/.config/rrsi/providers.env' >&2
        [[ "$old_xtrace" == 1 ]] && set -x
        return 1
    fi
    if [[ "$(stat -c '%a' "$envfile")" != 600 ]]; then
        printf '%s\n' 'providers.env must have mode 600' >&2
        [[ "$old_xtrace" == 1 ]] && set -x
        return 1
    fi
    source "$envfile" || { [[ "$old_xtrace" == 1 ]] && set -x; return 1; }
    selected="$requested"
    if [[ "$selected" == provider_a && -z "${PROVIDER_A_API_KEY:-}" && "$fallback" == --fallback && -n "${PROVIDER_C_API_KEY:-}" ]]; then selected=provider_c; fi
    if [[ "$selected" == provider_c && -z "${PROVIDER_C_API_KEY:-}" && "$fallback" == --fallback && -n "${PROVIDER_A_API_KEY:-}" ]]; then selected=provider_a; fi
    if [[ "$selected" == provider_a ]]; then key="${PROVIDER_A_API_KEY:-}"; base="${PROVIDER_A_BASE_URL:-https://api.provider-a.example/v1}"
    else key="${PROVIDER_C_API_KEY:-}"; base="${PROVIDER_C_BASE_URL:-https://api.provider-c.example/v1}"; fi
    if [[ -z "$key" ]]; then
        printf 'Missing credential for %s; exports unchanged\n' "$selected" >&2
        [[ "$old_xtrace" == 1 ]] && set -x
        return 1
    fi
    export OPENAI_API_KEY="$key" OPENAI_BASE_URL="$base" OPENAI_API_BASE="$base" RRSI_PROVIDER="$selected"
    unset key
    printf 'Provider selected: %s (%s)\n' "$selected" "$base"
    [[ "$old_xtrace" == 1 ]] && set -x
    return 0
}
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    printf '%s\n' 'Source this script to update the calling shell.' >&2
    exit 2
fi
_rrsi_use_provider "$@"
