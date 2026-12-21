var hold = new TaskCompletionSource();
bool third = false;
var pending = Dispatch.SendAsync(new() { () => hold.Task, () => Task.CompletedTask,
    () => { third = true; return Task.CompletedTask; } });
Console.WriteLine(third);
hold.SetResult();
await pending;

var names = new List<string> { "Li" };
var render = Roster.Prepare(names);
names.Add("Bo");
Console.WriteLine(render());

using var stop = new CancellationTokenSource();
var printer = new TaskCompletionSource();
var ticket = Receipt.PrintAsync(() => printer.Task, stop.Token);
stop.Cancel();
printer.SetResult();
try { await ticket; Console.WriteLine("ok"); }
catch (OperationCanceledException) { Console.WriteLine("cancel"); }

int called = 0;
Alerts.Publish(new() { () => false, () => { called++; return true; } });
Console.WriteLine(called);
