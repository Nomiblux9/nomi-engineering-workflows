import java.util.ArrayList;
import java.util.List;

public final class Draft {
    private final List<Stop> entries = new ArrayList<>();

    public Draft append(Stop stop) {
        entries.add(stop);
        return this;
    }

    public List<Stop> preview() {
        return List.copyOf(entries);
    }

    public Schedule publish() {
        return new Schedule(entries);
    }
}
