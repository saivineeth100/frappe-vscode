/**
 * Pure Extension Host performance utilities for Frappe test discovery & live streaming:
 * - `createTimedBatcher`: coalesces high-frequency IPC/UI updates on a bounded timer
 * - `mapWithConcurrency`: bounded-parallel async traversal that periodically yields
 */

export interface TimedBatcher<T> {
    push(item: T): void;
    flushNow(): void;
    dispose(): void;
}

export function createTimedBatcher<T>(
    delayMs: number,
    onFlush: (items: T[]) => void,
): TimedBatcher<T> {
    let buffer: T[] = [];
    let timer: NodeJS.Timeout | undefined;
    let disposed = false;

    const flush = () => {
        if (timer) {
            clearTimeout(timer);
            timer = undefined;
        }
        if (disposed || buffer.length === 0) {
            return;
        }
        const batch = buffer;
        buffer = [];
        onFlush(batch);
    };

    return {
        push(item: T): void {
            if (disposed) {
                return;
            }
            buffer.push(item);
            if (!timer) {
                timer = setTimeout(flush, Math.max(1, delayMs));
            }
        },
        flushNow(): void {
            flush();
        },
        dispose(): void {
            disposed = true;
            buffer = [];
            if (timer) {
                clearTimeout(timer);
                timer = undefined;
            }
        },
    };
}

export async function mapWithConcurrency<T, R>(
    items: readonly T[],
    concurrency: number,
    worker: (item: T, index: number) => Promise<R>,
): Promise<R[]> {
    const count = items.length;
    if (count === 0) {
        return [];
    }
    const results = new Array<R>(count);
    const limit = Math.max(1, Math.min(concurrency, count));
    let nextIndex = 0;

    const runWorker = async () => {
        let processed = 0;
        while (nextIndex < count) {
            const idx = nextIndex;
            nextIndex += 1;
            results[idx] = await worker(items[idx], idx);
            processed += 1;
            if (processed % 16 === 0) {
                await new Promise<void>((resolve) => setImmediate(resolve));
            }
        }
    };

    const workers: Promise<void>[] = [];
    for (let i = 0; i < limit; i += 1) {
        workers.push(runWorker());
    }
    await Promise.all(workers);
    return results;
}
