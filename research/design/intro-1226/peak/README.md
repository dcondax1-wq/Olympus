# The real mountain (for the opening film)
`pip install rasterio`, then `python3 get.py matter 2617050 1091750 2.2 0.5 && mv matter_0.5.npy matter_near.npy` and `python3 get.py matter 2617050 1091750 6 2 && mv matter_2.npy matter_far.npy` (15 s, 270 MB of tiles, never committed).
`peak.h` = the mountain (header only, C++17, -fopenmp). `still.cpp` = the example: `g++ -Ofast -march=native -fopenmp -o still still.cpp && PEAK_CACHE=phone.lit ./still out.png 603 1311 phone 9 -100000 .36 .6`.
Look (chosen): VIEW 72, sun -88 / 22, SNOW .605, fill .6. Change them only after showing the lead.
Heights: swissALTI3D, open geodata, "Source: Federal Office of Topography swisstopo" (goes into docs, never on the film).
