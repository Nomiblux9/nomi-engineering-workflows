public static class Roster
{
    public static Func<string> Prepare(List<string> names)
    {
        var text = string.Join(",", names);
        return () => text;
    }
}
