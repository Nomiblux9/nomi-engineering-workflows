import java.util.*;
record Bundle(Map<String,List<String>> groups) {
    Bundle {
        Map<String,List<String>> m = new HashMap<>();
        groups.forEach((key,list) -> m.put(key,List.copyOf(list)));
        groups = Map.copyOf(m);
    }
}
class Editor {
    private final Map<String,List<String>> groups = new HashMap<>();
    void add(String group, String member) {
        groups.computeIfAbsent(group,g -> new ArrayList<>()).add(member);
    }
    Bundle freeze() { return new Bundle(groups); }
}
