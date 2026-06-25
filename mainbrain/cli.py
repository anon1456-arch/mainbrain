"""CLI entry point for MAINBRAIN."""

from __future__ import annotations

import argparse
import asyncio
import sys


def main() -> None:
    """MAINBRAIN CLI."""
    parser = argparse.ArgumentParser(prog="mainbrain", description="Passive RF Situational Awareness Platform")
    subparsers = parser.add_subparsers(dest="command")

    # serve
    serve_parser = subparsers.add_parser("serve", help="Start the API server")
    serve_parser.add_argument("--host", default="0.0.0.0")
    serve_parser.add_argument("--port", type=int, default=8000)
    serve_parser.add_argument("--reload", action="store_true")

    # pipeline
    pipe_parser = subparsers.add_parser("pipeline", help="Run signal processing pipeline")
    pipe_parser.add_argument("--device", default="hackrf")
    pipe_parser.add_argument("--freq", type=int, default=433_000_000)
    pipe_parser.add_argument("--rate", type=int, default=2_000_000)
    pipe_parser.add_argument("--gain", type=float, default=40.0)

    # record
    rec_parser = subparsers.add_parser("record", help="Record IQ samples to SigMF")
    rec_parser.add_argument("--duration", type=float, default=10.0)
    rec_parser.add_argument("--output", default="data/sigmf")
    rec_parser.add_argument("--device", default="hackrf")

    args = parser.parse_args()

    if args.command == "serve":
        _run_serve(args)
    elif args.command == "pipeline":
        asyncio.run(_run_pipeline(args))
    elif args.command == "record":
        asyncio.run(_run_record(args))
    else:
        parser.print_help()
        sys.exit(1)


def _run_serve(args: argparse.Namespace) -> None:
    """Start the FastAPI server."""
    import uvicorn

    uvicorn.run(
        "mainbrain.visualization.api:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


async def _run_pipeline(args: argparse.Namespace) -> None:
    """Run the signal processing pipeline."""
    from mainbrain.core.config import settings
    from mainbrain.hardware.factory import create_device
    from mainbrain.orchestration.pipeline import SignalPipeline

    settings.sdr.device_type = args.device
    settings.sdr.center_freq_hz = args.freq
    settings.sdr.sample_rate_hz = args.rate
    settings.sdr.gain_db = int(args.gain)

    device = create_device(args.device)
    pipeline = SignalPipeline(device=device)
    pipeline.on_detection(lambda d: print(f"[DETECTION] {d.signal_type.value} @ {d.center_freq_hz:.0f} Hz"))

    await pipeline.start()
    try:
        await pipeline.run()
    except KeyboardInterrupt:
        pass
    finally:
        await pipeline.stop()


async def _run_record(args: argparse.Namespace) -> None:
    """Record IQ samples to SigMF file."""
    import numpy as np

    from mainbrain.core.config import settings
    from mainbrain.hardware.factory import create_device
    from mainbrain.visualization.sigmf_archive import SigMFArchiver

    device = create_device(args.device)
    archiver = SigMFArchiver(args.output)

    total_samples = int(args.duration * settings.sdr.sample_rate_hz)
    chunk_size = 65536
    collected: list = []

    async with device:
        await device.set_frequency(settings.sdr.center_freq_hz)
        await device.set_sample_rate(settings.sdr.sample_rate_hz)
        remaining = total_samples
        while remaining > 0:
            n = min(chunk_size, remaining)
            samples = await device.read_samples(n)
            collected.append(samples)
            remaining -= len(samples)

    all_samples = np.concatenate(collected)
    rec_id = archiver.save_recording(
        all_samples,
        settings.sdr.center_freq_hz,
        settings.sdr.sample_rate_hz,
        description=f"Recording: {args.duration}s @ {settings.sdr.center_freq_hz} Hz",
    )
    print(f"Saved recording: {rec_id}")


if __name__ == "__main__":
    main()
