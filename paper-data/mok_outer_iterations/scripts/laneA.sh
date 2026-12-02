#!/bin/bash
S=/Users/philipc/claude-runs/mokouter/scripts/run_member.sh; L=/Users/philipc/claude-runs/mokouter/logs
for v in base30 it100 tight100; do $S $v mesh mesh64 2 > $L/$v-mesh64.out 2>&1; done
$S it100 mesh mesh96 2 > $L/it100-mesh96.out 2>&1
