using MoreLinq.Experimental.Async;

static void Check(string key, bool observed) {
    if (!observed) throw new Exception(key);
    Console.WriteLine(key + " reproduced");
}

var always = new Source(() => new(true));
var empty = new Source(() => new(false));
try {
    _ = new[] {always}.Merge(0);
    throw new Exception();
} catch (ArgumentOutOfRangeException) {
    Check("nonpositive", true);
}

var late = new Source(() => new(true));
await using (var it = new[] {always, late}.Merge(2).GetAsyncEnumerator()) {
    for (int i = 0; i < 100; i++)
        if (!await it.MoveNextAsync()) throw new Exception();
    Check("synchronous-starvation", late.Reads == 0);
}

// Model the unbounded outer sequence with a finite high-water mark.
var inputs = Enumerable.Range(0, 256).Select(_ => new Source(() => new(true))).ToList();
await using (var it = inputs.Merge(1).GetAsyncEnumerator()) {
    if (!await it.MoveNextAsync()) throw new Exception();
    Check("eager-outer", inputs.All(x => x.Opened));
}

var released = new TaskCompletionSource();
var closing = new Source(() => new(false), () => new ValueTask(released.Task));
var next = new Source(() => new(true));
await using (var it = new[] {closing, next}.Merge(1).GetAsyncEnumerator()) {
    var step = it.MoveNextAsync();
    Check("overlap-disposal", closing.Disposed && next.Reads > 0 && !released.Task.IsCompleted);
    released.SetResult();
    await step;
}

var broken = new Source(() => new(true), () => ValueTask.FromException(new IOException()));
var skipped = new Source(() => new(true));
var reader = new[] {broken, skipped}.Merge(2).GetAsyncEnumerator();
await reader.MoveNextAsync();
try {
    await reader.DisposeAsync();
    throw new Exception();
} catch (IOException) {
    Check("disposal-abort", skipped.Opened && !skipped.Disposed);
}

// Only the third source can naturally release the first. The second returns
// false asynchronously. Use inline continuations to observe the resulting wait.
var a = new TaskCompletionSource<bool>();
var b = new TaskCompletionSource<bool>();
var first = new Source(() => new(a.Task));
var second = new Source(() => new(b.Task));
var third = new Source(() => { a.TrySetResult(false); return new(false); });
await using (var it = new[] {first, second, third}.Merge(2).GetAsyncEnumerator()) {
    var move = it.MoveNextAsync().AsTask();
    b.SetResult(false);
    Check("idle-slot", second.Disposed && third.Reads == 0 && !move.IsCompleted);
    a.TrySetResult(false);
    if (await move || third.Reads == 0) throw new Exception();
}

sealed class Source(Func<ValueTask<bool>> move, Func<ValueTask>? close = null)
    : IAsyncEnumerable<int>, IAsyncEnumerator<int> {
    public int Reads;
    public bool Opened, Disposed;
    public int Current => 42;
    public IAsyncEnumerator<int> GetAsyncEnumerator(CancellationToken ct = default) {
        Opened = true;
        return this;
    }
    public ValueTask<bool> MoveNextAsync() { Reads++; return move(); }
    public ValueTask DisposeAsync() {
        Disposed = true;
        return close?.Invoke() ?? ValueTask.CompletedTask;
    }
}
