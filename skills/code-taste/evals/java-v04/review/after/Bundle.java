import java.util.*;
record Bundle(Map<String,List<String>> groups) {
    Bundle {
        groups = Map.copyOf(groups);
    }
}
class Editor {
    private final Map<String,List<String>> groups = new HashMap<>();
    void add(String group, String member) {
        groups.computeIfAbsent(group,g -> new ArrayList<>()).add(member);
    }
    Bundle freeze() { return new Bundle(groups); }
}
