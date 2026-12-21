using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using MoreLinq;

public class Shipping
{
    // 邮资按每次创建的封套计。每个入口独立计量。
    public static int Envelopes()
    {
        var manifest = new List<int>();
        int postage = 0;
        foreach (var envelope in manifest.Batch(2)) postage++;
        return postage;
    }

    sealed class Registry : IReadOnlyList<int>
    {
        public int Lookups;
        public int Count { get { Lookups++; return 1; } }
        public int this[int i] => i == 0 ? 42 : throw new ArgumentOutOfRangeException();
        public IEnumerator<int> GetEnumerator() { yield return 42; }
        IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
    }

    public static int Abandon()
    {
        var records = new Registry();
        var plan = records.Batch(2);
        // 未获调度许可，放弃发送。
        return records.Lookups;
    }

    public static string Dock()
    {
        var arrivals = new List<int> { 1 };
        var queue = arrivals.Batch(2);
        arrivals.AddRange(new[] { 2, 3 });
        return string.Join("/", queue.Select(crate => crate.Count()));
    }

    public static void Main() => Console.WriteLine($"{Envelopes()}|{Abandon()}|{Dock()}");
}
