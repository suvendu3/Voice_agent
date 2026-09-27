"""Local tool/RAG microbenchmark; not a speech-to-speech latency guarantee."""
from __future__ import annotations

import argparse
import asyncio
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.backend import InProcessBackend
from agent.rag import BM25Retriever, load_chunks
from agent.state import CallState
from agent.tools.executor import ToolExecutor


def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, int((len(ordered) - 1) * p)))]


async def run(iterations: int) -> None:
    state = CallState(caller_phone="+919876543210")
    executor = ToolExecutor(InProcessBackend(), BM25Retriever(load_chunks()), state)
    await executor.lookup_caller()
    await executor.verify_identity("4321")
    durations = []
    for _ in range(iterations):
        start = time.perf_counter()
        await executor.search_knowledge_base("Smart 399 data allowance and 5G")
        durations.append((time.perf_counter() - start) * 1000)
    print(f"local tool + BM25 RAG ({iterations} turns):")
    print(f"  p50 {statistics.median(durations):.2f} ms")
    print(f"  p95 {percentile(durations, .95):.2f} ms")
    print(f"  mean {statistics.mean(durations):.2f} ms")
    print("Does not include STT, hosted LLM, TTS, LiveKit, carrier, or Chroma model warm-up.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=200)
    args = parser.parse_args()
    asyncio.run(run(max(1, args.iterations)))
