// Post-hoc translation of run/on.json verification.test entries, not original scores.
import java.util.*;
import java.util.concurrent.*;

class FollowUp {
    public static void main(String[] args) {
        switch (args[0]) {
            case "Alias" -> {
                var a = new Alias("old");
                assert a.patch(new Change(false, null)).equals(a);
                assert a.patch(new Change(true, null)).value() == null;
                assert a.patch(new Change(true, "")).value().isEmpty();
            }
            case "Batch" -> {
                var original = new ArrayList<>(List.of("a", "a", "b"));
                assert Host.withFooter(original).equals(List.of("a", "a", "b", "END"));
                assert original.equals(List.of("a", "a", "b"));
                assert Host.withFooter(List.of()).equals(List.of("END"));
            }
            case "Bundle" -> {
                var editor = new Editor();
                editor.add("group", "a");
                var frozen = editor.freeze().groups().get("group");
                editor.add("group", "b");
                assert frozen.equals(List.of("a"));
                try {
                    frozen.add("c");
                    throw new AssertionError("mutable group");
                } catch (UnsupportedOperationException expected) {
                    // Correct snapshot.
                }
            }
            case "Catalog" -> {
                var key = new RecordKey("n", "code");
                var old = new Item(key, 1, true, "old");
                var gone = new Item(key, 2, false, "gone");
                var other = new Item(new RecordKey("other", "code"), 1, true, "other");
                for (var input : List.of(List.of(old, gone, other), List.of(gone, old, other))) {
                    assert Catalog.current(input).equals(Map.of(other.key(), other));
                }
            }
            case "Delivery" -> {
                var gate = new CompletableFuture<Void>();
                var marks = new ArrayList<String>();
                var result = Delivery.send("p", p -> gate, marks::add).toCompletableFuture();
                assert !result.isDone() && marks.isEmpty();
                var failure = new IllegalArgumentException("write failed");
                gate.completeExceptionally(failure);
                try {
                    result.join();
                    throw new AssertionError("false success");
                } catch (CompletionException e) {
                    assert e.getCause() == failure && marks.isEmpty();
                }
                var ok = Delivery.send("q", p -> CompletableFuture.completedFuture(null), marks::add);
                assert ok.toCompletableFuture().join().equals("q") && marks.equals(List.of("q"));
            }
            case "Route" -> { assert Host.run("abc").equals("ABC"); }
            default -> throw new AssertionError();
        }
    }
}
