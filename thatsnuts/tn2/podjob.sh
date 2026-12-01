# diag job
set -x
ls -la /usr/lib/x86_64-linux-gnu/libcuda* /usr/lib/x86_64-linux-gnu/libnvidia-ptxjitcompiler* 2>&1 | head
nvidia-smi
python3 -c "
import ctypes
c=ctypes.CDLL('libcuda.so.1'); r=c.cuInit(0); n=ctypes.c_int(); c.cuDeviceGetCount(ctypes.byref(n)); v=ctypes.c_int(); c.cuDriverGetVersion(ctypes.byref(v)); print('cuInit',r,'count',n.value,'drv',v.value)"
echo "CVD=$CUDA_VISIBLE_DEVICES NVD=$NVIDIA_VISIBLE_DEVICES"
cat > /w/work/d.py <<'P'
import bpy
p=bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX','CUDA'):
    p.compute_device_type=t; p.refresh_devices(); print('DEV',t,[(d.name,d.type) for d in p.devices])
P
/w/blender/blender -b --debug-cycles -P /w/work/d.py 2>&1 | grep -iE "cuda|optix|DEV|error" | head -30
if [ ! -x /w/bl45/blender-4.5.3-linux-x64/blender ]; then mkdir -p /w/bl45 && curl -sL https://download.blender.org/release/Blender4.5/blender-4.5.3-linux-x64.tar.xz | tar -xJ -C /w/bl45; fi
/w/bl45/blender-4.5.3-linux-x64/blender -b -P /w/work/d.py 2>&1 | grep -E "DEV|rror" | head
