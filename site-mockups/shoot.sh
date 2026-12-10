cd /tmp/claude-1000/s/002406404609/scratchpad/site
rm -rf ffprof; mkdir ffprof
for p in login home me ranks crew profile staff; do timeout -s KILL 45 firefox --headless --no-remote --profile $PWD/ffprof --window-size=896,1996 --screenshot $PWD/$p.png file://$PWD/$p.html >/dev/null 2>&1; done
rm -rf ffprof
