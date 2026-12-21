public static class Roster
{
    public static Func<string> Prepare(List<string> names)
        => () => string.Join(",", names);
}
