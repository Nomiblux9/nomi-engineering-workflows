import java.util.*;

final class Digest {
    static List<String> collect(List<List<String>> sections) {
        return sections.stream().flatMap(section -> section.stream().distinct()).toList();
    }
}
