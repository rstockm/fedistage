#!/bin/sh
# Reads the paths a pull request changes, one per line. Prints "subset" if none of them can affect
# the document import, so that the slow conversion tests may be skipped, otherwise "all".
# Only known paths are listed: anything new or unknown runs everything, and so does no input.
result=all
while IFS= read -r path; do
    case $path in
        tests/test_import.py | tests/test_keynote.py) echo all; exit ;;
        *.md | LICENSE | CloudronManifest.json) ;;
        docs/* | openspec/* | specs/* | deploy/* | static/* | templates/* | locale/*) ;;
        tests/test_*.py | tests/smoke.py | tests/fakemasto.py | apps/fedi/*) ;;
        apps/talks/views_*.py | apps/talks/urls.py | apps/talks/middleware.py | apps/talks/context.py) ;;
        apps/talks/conversations.py | apps/talks/avatar.py | apps/talks/wikidata.py) ;;
        apps/talks/facets.py | apps/talks/filters.py | apps/talks/grouping.py | apps/talks/hashtags.py) ;;
        *) echo all; exit ;;
    esac
    result=subset
done
echo $result
