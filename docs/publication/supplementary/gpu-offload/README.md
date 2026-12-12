# Optional GPU offload in fastp-mt: design and measurements

This note holds the GPU material that the Application Note on fastp-mt only
summarises. The main result of fastp-mt is its multithreaded CPU pipeline. The
CUDA build is optional. The CPU build does not need it.

The software was named fastp-gpu until December 2026. The measurements below
were made with release v1.3.3-fastp-d0bromir.17 unless stated otherwise.

## 1. What runs on the GPU

Build with `WITH_CUDA=1`. Workers pack reads into pinned host buffers and send
each batch to one kernel (`filter_and_stats_warp_kernel`). Each read maps to one
32-thread warp.

1. Phase 1 counts N bases, low-quality bases and total quality with a stride-32
   scan. Five `__shfl_down_sync` rounds reduce the counts.
2. In phase 2, lane 0 applies the quality, length and N-base thresholds.
   Rejected reads exit.
3. Phase 3 computes the per-cycle histograms and the 4-mer table for passing reads.

Decompression, parsing, quality trimming, polyG/polyX clipping, UMI extraction
and output compression run on the CPU in both builds. Each GPU wrapper owns eight
slots of pinned buffers, device buffers and CUDA streams, so transfers overlap
with CPU trimming of the next batch. A run uses up to two GPUs. Standard gzip is
one sequential stream, so GPU decompression with nvCOMP is enabled only for BGZF
input.

### Reversible statistics

The device computes post-filter statistics for every valid read of a batch. Some
of these reads are rejected later, for example as a failing mate, an adapter
dimer or a duplicate. An exact inverse of `Stats::statRead()`, `unstatRead()`,
removes them again. All counters are integers, so the reversal is exact. Only the
GPU path uses it. We did not measure a wall-time benefit of the rollback on its
own.

## 2. Output

GPU output was bit-identical to the CPU build on two A100 GPUs (CUDA 13.1) and on
an RTX 3050 Laptop GPU. See [cuda13-validation](../cuda13-validation/README.md)
and [rtx3050-laptop](../rtx3050-laptop/README.md).

## 3. One pipeline segment

WGS SE 6.3 GiB (80.3 M reads), `-w 1`. A single-threaded CPU routine with the GPU
path's packing layout took 85.6 s for packing, filtering and statistics. The GPU
path took 12.3 s for the same segment, including packing and both transfers.
These are accumulated stage timings, not whole-program times. They do not predict
the end-to-end effect below. Data: [ablation-experiment](../ablation-experiment/README.md).

## 4. Whole runs on a fixed number of cores

Each run was confined to C cores with `taskset` and received `-w C`. The host has
128 ARM Neoverse N1 cores and two NVIDIA A100 80 GB GPUs. Both GPUs were used.
Three repeats, page cache cleared before each run.

Experiment A, October 2026 ([core-budget-experiment](../core-budget-experiment/README.md)).
Mean +- SD. Delta: CUDA build relative to CPU build.

| data | C | CPU build (s) | CUDA build (s) | delta wall | delta CPU time |
|---|---|---|---|---|---|
| SE 6.3 GiB | 4 | 149.2 +- 0.8 | 140.0 +- 1.8 | -6.2% | -6.9% |
| SE 6.3 GiB | 8 | 98.0 +- 1.3 | 92.2 +- 2.3 | -6.0% | -6.6% |
| SE 6.3 GiB | 16 | 80.0 +- 0.5 | 80.7 +- 0.3 | +0.8% | -7.0% |
| PE 18.1 GiB | 4 | 453.3 +- 3.7 | 422.1 +- 1.6 | -6.9% | -7.0% |
| PE 18.1 GiB | 8 | 226.7 +- 0.4 | 212.5 +- 0.5 | -6.3% | -6.6% |
| PE 18.1 GiB | 16 | 133.2 +- 3.3 | 127.2 +- 2.0 | -4.6% | -6.5% |
| PE 38.5 GiB | 8 | 811.1 +- 0.6 | 747.5 +- 2.4 | -7.8% | -7.7% |
| PE 38.5 GiB | 16 | 427.3 +- 4.9 | 412.5 +- 2.6 | -3.5% | -7.4% |

Experiment B, November 2026 ([equal-core-experiment](../equal-core-experiment/README.md)).
Wall time of the CUDA build relative to the CPU build, with Welch's p-value.

| data | 8 cores | 16 cores | 32 cores |
|---|---|---|---|
| SE 6.3 GiB | -4.3% (p=0.015) | +0.3% (p=0.10) | +0.4% (p=0.031) |
| PE 12.7 GiB | -6.1% (p<0.001) | -3.2% (p=0.016) | -0.5% (p=0.11) |
| PE 18.1 GiB | -6.4% (p=0.004) | -4.0% (p=0.007) | +0.3% (p=0.25) |
| PE 38.5 GiB | -7.9% (p<0.001) | -4.9% (p<0.001) | -3.2% (p<0.001) |

The CUDA build needed 3.2-7.9% less wall time in 8 of 12 settings. On 32 cores a
reduction remained only on the 38.5 GiB set. CPU time (user + sys) was 5.5-7.9%
lower in all 12 settings.

## 5. Whole runs without a core limit

Same four datasets at `-w` 8, 16 and 32, three to five repeats
([bioautomation-revision/SUMMARY.md](../bioautomation-revision/SUMMARY.md), table
"GPU vs CPU"). Wall time changed by -13.1% to +0.6%. The CUDA build needed less
wall time in 2 of 12 settings: the 38.5 GiB set at `-w 8` (-13.1%) and the
12.7 GiB set at `-w 8` (-1.0%).

`docs/publication/figures/fig_bioadv_scaling.csv` also holds single runs of an
earlier build in GPU mode (rows `d0bromir_gpu`). The figure in the paper does not
plot them.

## 6. Laptop GPU

On an RTX 3050 Laptop GPU with the panel inputs, the CUDA build was not faster
than the CPU build. No difference was significant at the 5% level (three repeats,
[rtx3050-laptop](../rtx3050-laptop/README.md)).

## 7. Conclusion

The GPU takes over filtering and statistics. Decompression, parsing and
compression remain on the CPU. On free cores, the CPU workers do the offloaded
work in parallel. Little wall time is then left to save. We recommend the CPU
build.
