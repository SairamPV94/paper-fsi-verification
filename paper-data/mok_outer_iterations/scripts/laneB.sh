#!/bin/bash
S=/Users/philipc/claude-runs/mokouter/scripts/run_member.sh; L=/Users/philipc/claude-runs/mokouter/logs
for v in base30 it100 tight100; do $S $v timestep dt0.1 2 > $L/$v-dt0.1.out 2>&1; done
$S base30 mesh mesh96 2 > $L/base30-mesh96.out 2>&1
$S tight100 mesh mesh96 2 > $L/tight100-mesh96.out 2>&1
