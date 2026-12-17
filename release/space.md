---
title: Citadelle Benchmark
emoji: 🏰
colorFrom: blue
colorTo: red
sdk: static
app_file: index.html
license: mit
short_description: Can AI agents rebuild Haiti’s Citadelle in Blender?
datasets:
  - bigberty/citadelle-benchmark
tags:
  - blender
  - cultural-heritage
  - haiti
  - 3d-generation
  - benchmark
---

# Citadelle Benchmark

One prompt, 45 minutes, and an empty folder. Can an agent reconstruct the Citadelle
Henry in northern Haiti? How well does it reproduce the painted details of a Tap-Tap?

This static companion to [haiti.la](https://haiti.la/citadellebenchmark/) presents the
research questions, both prompts and the planned roster. The first release is the
protocol. The Space runs no models and does not request GPU hardware.

- [Read the code and reproduce the study on GitHub](https://github.com/big-bert/citadelle-benchmark)
- [Download the complete source snapshot from this Space](https://huggingface.co/spaces/bigberty/citadelle-benchmark/resolve/main/citadelle-benchmark-source.zip)
- [Load the prompts and check their hashes](https://huggingface.co/datasets/bigberty/citadelle-benchmark)
- [Explore the two names and the proposed experiment](https://haiti.la/citadellebenchmark/#names)

We welcome feedback from Haitian historians, architects, artists and AI researchers.
Which details would you use to tell a faithful reconstruction from a convincing generic fortress?
[Join the discussion](https://huggingface.co/spaces/bigberty/citadelle-benchmark/discussions).

By Bertrand Martin and MMPB Studio. Code is MIT licensed. Prompts and benchmark
data are CC BY 4.0. The evaluation adapts Caleb Fahlgren’s
[One-Shot 3D Bench](https://huggingface.co/datasets/cfahlgren1/oneshot-3d-bench).
