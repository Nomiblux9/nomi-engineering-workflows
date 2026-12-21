public static class Dispatch
{
    public static async Task SendAsync(List<Func<Task>> jobs)
    {
        var active = new List<Task>();
        foreach (var job in jobs)
        {
            if (active.Count == 2)
                active.Remove(await Task.WhenAny(active));
            active.Add(job());
        }
        await Task.WhenAll(active);
    }
}
