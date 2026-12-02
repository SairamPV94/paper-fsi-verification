# Isolated solids4foam build of development 3eefd2bb8 for the Mok outer-iteration check
source ~/bin/load-openfoam v2512 >/dev/null 2>&1
OLD_LIB=$FOAM_USER_LIBBIN; OLD_BIN=$FOAM_USER_APPBIN
export WM_PROJECT_USER_DIR=/Users/philipc/OpenFOAM/mokouter-v2512
export FOAM_USER_LIBBIN=$WM_PROJECT_USER_DIR/platforms/$WM_OPTIONS/lib
export FOAM_USER_APPBIN=$WM_PROJECT_USER_DIR/platforms/$WM_OPTIONS/bin
strip_path() { echo "$1" | tr ':' '\n' | grep -v -x -F "$2" | paste -sd: -; }
export PATH=$FOAM_USER_APPBIN:$(strip_path "$PATH" "$OLD_BIN")
export DYLD_LIBRARY_PATH=$FOAM_USER_LIBBIN:$(strip_path "${DYLD_LIBRARY_PATH:-}" "$OLD_LIB")
export FOAM_LD_LIBRARY_PATH=$FOAM_USER_LIBBIN:$(strip_path "${FOAM_LD_LIBRARY_PATH:-}" "$OLD_LIB")
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export SOLIDS4FOAM_ROOT=/Users/philipc/claude-runs/s4f-mokouter-build
