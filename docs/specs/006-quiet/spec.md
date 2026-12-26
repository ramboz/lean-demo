---
status: ready
---

# Spec 006: Only the exit code

## Why

A script that only wants to know whether all is well has to throw the output away.

## What is in

`--quiet`.

## What is not

Levels of quiet, and leaving out what is said on stderr.

## Slices

| Slice | What | Needs |
|---|---|---|
| 006-01 | [Problems are not printed](slice-01-quiet.md) |  |
