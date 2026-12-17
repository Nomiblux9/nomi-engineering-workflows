import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
class RelayCheck {
    static void fails(CompletionStage<Integer> stage,Throwable cause) {
        try {stage.toCompletableFuture().join(); throw new AssertionError();}
        catch(CompletionException e) {
            Throwable root=e;
            while(root.getCause()!=null) root=root.getCause();
            assert root==cause;
        }
    }
    public static void main(String[] args) throws Exception {
        var sent=new CopyOnWriteArrayList<String>();
        var gate=new CompletableFuture<Void>();
        var err=new IllegalArgumentException("failure");
        Relay r=new Relay(id->{
            sent.add(id);
            if(id.equals("sync")) throw err;
            return id.equals("wait")?gate:CompletableFuture.completedFuture(null);
        });
        switch(args[0]) {
        case "1" -> {
            assert r.flush(List.of()).toCompletableFuture().join()==0 && sent.isEmpty();
            r.send("z").toCompletableFuture().join();
            assert r.flush(List.of("a","a")).toCompletableFuture().join()==2;
            assert sent.equals(List.of("z","a","a"));
        }
        case "2" -> {
            var ids=new ArrayList<>(List.of("wait","b"));
            var f=r.flush(ids).toCompletableFuture();
            ids.clear();
            assert !f.isDone() && !sent.contains("b");
            assert r.flush(List.of("other")).toCompletableFuture().join()==1;
            gate.complete(null);
            assert f.join()==2 && sent.stream().filter(x->!x.equals("other")).toList().equals(List.of("wait","b"));
        }
        case "3" -> {
            var f=r.flush(List.of("wait","b"));
            gate.completeExceptionally(err);
            fails(f,err); assert sent.equals(List.of("wait"));
        }
        case "4" -> {
            fails(r.flush(List.of("sync","b")),err); assert sent.equals(List.of("sync"));
            sent.clear(); fails(r.flush(List.of("a","sync","b")),err);
            assert sent.equals(List.of("a","sync"));
        }
        case "5" -> {
            var n=new AtomicInteger();
            Relay bulk=new Relay(id->{n.incrementAndGet();return CompletableFuture.completedFuture(null);});
            assert bulk.flush(Collections.nCopies(50000,"x")).toCompletableFuture().join()==50000;
            assert n.get()==50000;
        }
        default -> throw new AssertionError();
        }
    }
}
