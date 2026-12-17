import java.util.*;
record Labels(List<String> values) {
    Labels { values = List.copyOf(values); }
}
class LabelsBuilder {
    private final List<String> values = new ArrayList<>();
    void add(String label) { values.add(label); }
    Labels finish() { return new Labels(values.stream().toList()); }
}
