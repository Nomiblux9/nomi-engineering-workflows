import java.util.*;
record Change(boolean supplied, String value) {}
record Alias(String value) {
    Alias patch(Change c) {
        var update = Optional.ofNullable(c.value()).filter(v -> c.supplied());
        return update.map(Alias::new).orElse(this);
    }
}
