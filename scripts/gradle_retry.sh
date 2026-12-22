#!/bin/bash
# Run gradlew in the current folder and keep its output in ../build.log. Try again if Maven
# Central or another server refused a download, which says nothing about the code.
set -o pipefail
for wait in 60 120 240 0; do
  ./gradlew --no-daemon "$@" 2>&1 | tee ../build.log && exit 0
  grep -q 'status code \(429\|5[0-9][0-9]\)' ../build.log || exit 1
  sleep $wait
done
exit 1
