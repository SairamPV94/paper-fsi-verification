# Sonic environment of the study (isolated solids4foam development 0fcb7307c build, OpenFOAM v2512, PETSc 3.24.1)
source ~/OpenFOAM/env-v2512.sh
export WM_PROJECT_USER_DIR=/scratch/pcardiff/OpenFOAM/mmsverif-v2512
export FOAM_USER_LIBBIN=$WM_PROJECT_USER_DIR/platforms/$WM_OPTIONS/lib
export FOAM_USER_APPBIN=$WM_PROJECT_USER_DIR/platforms/$WM_OPTIONS/bin
export PATH=$FOAM_USER_APPBIN:/scratch/pcardiff/s4f-mmsverif/applications/scripts:$PATH
export LD_LIBRARY_PATH=$FOAM_USER_LIBBIN:$LD_LIBRARY_PATH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
