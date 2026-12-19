#!/usr/bin/env bash
set -euo pipefail

if (( $# < 1 || $# > 2 )); then
    printf 'Usage: %s OUTPUT_DIR [RELEASE_TAG]\n' "$0" >&2
    exit 2
fi

output_dir=$1
tag=${2-}
commit=$(git rev-parse --verify HEAD)
release_version='(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)'

if (( $# == 2 )); then
    if [[ ! $tag =~ ^v${release_version}$ ]]; then
        printf 'Release tag %s must use vMAJOR.MINOR.PATCH.\n' "$tag" >&2
        exit 1
    fi
    if ! tag_commit=$(git rev-parse --verify --quiet "refs/tags/$tag^{commit}") || [[ $tag_commit != "$commit" ]]; then
        printf 'Release tag %s must point to HEAD.\n' "$tag" >&2
        exit 1
    fi
    version=${tag#v}
    package="agents-$version"
else
    version=$(git show "$commit:VERSION")
    if [[ ! $version =~ ^${release_version}(-dev)?$ ]]; then
        printf 'VERSION must be MAJOR.MINOR.PATCH or MAJOR.MINOR.PATCH-dev.\n' >&2
        exit 1
    fi
    package="agents-$version-${commit:0:12}"
fi

archive="$package.tar.gz"
mkdir -p -- "$output_dir"
if [[ -n $tag ]]; then
    staging_dir=$(mktemp -d)
    trap 'rm -rf -- "$staging_dir"' EXIT
    git archive --format=tar --prefix="$package/" "$commit" | tar -xf - -C "$staging_dir"
    staged_version="$staging_dir/$package/VERSION"
    rm -f -- "$staged_version"
    printf '%s\n' "$version" > "$staged_version"
    tar -czf "$output_dir/$archive" -C "$staging_dir" "$package"
else
    git archive --format=tar.gz --prefix="$package/" --output="$output_dir/$archive" "$commit"
fi
(
    cd -- "$output_dir"
    shasum -a 256 "$archive" > SHA256SUMS
)
