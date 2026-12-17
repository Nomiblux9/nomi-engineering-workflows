import java.util.LinkedHashMap;
import java.util.List;
import java.util.TreeSet;

public record Schedule(List<Stop> stops) {
    public Schedule {
        if (stops.isEmpty()) throw new IllegalArgumentException("empty schedule");

        var devices = new LinkedHashMap<String, TreeSet<Integer>>();
        for (Stop stop : stops) {
            if (stop.device().isBlank()) throw new IllegalArgumentException("blank device");
            if (stop.slots().isEmpty()) throw new IllegalArgumentException("empty slots");

            var slots = devices.computeIfAbsent(stop.device(), key -> new TreeSet<>());
            for (int slot : stop.slots()) {
                if (slot < 0) throw new IllegalArgumentException("negative slot");
                slots.add(slot);
            }
        }

        stops = devices.entrySet().stream()
            .map(entry -> new Stop(entry.getKey(), List.copyOf(entry.getValue())))
            .toList();
    }
}
