#!/bin/sh
# Run from the root of the pinned checkout. Normalize the generated RPC stub's __FILE__.
exec clang "-ffile-prefix-map=$PWD=." "$@"
