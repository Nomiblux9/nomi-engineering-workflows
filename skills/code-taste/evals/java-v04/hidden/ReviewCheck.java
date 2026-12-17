import java.util.*;
import java.util.concurrent.*;
class ReviewCheck {
    public static void main(String[] args) {
        var k=new RecordKey("n","key");
        var old=new Item(k,1,true,"old");
        var gone=new Item(k,2,false,"gone");
        switch(args[0]) {
        case "Alias" -> {
            Alias a=new Alias("before");
            assert a.patch(new Change(true,null)).value()==null;
            assert a.patch(new Change(false,null)).equals(a);
            assert a.patch(new Change(true,"")).value().isEmpty();
        }
        case "Batch" -> {assert Host.withFooter(List.of("a","a")).equals(List.of("a","a","END"));}
        case "Bundle" -> {
            var editor=new Editor();editor.add("g","one");var b=editor.freeze();
            editor.add("g","two");assert b.groups().get("g").equals(List.of("one"));
        }
        case "Catalog" -> {assert Catalog.current(List.of(gone,old)).isEmpty();}
        case "Delivery" -> {
            var e=new RuntimeException();
            var stage=Delivery.send("p",p->CompletableFuture.failedFuture(e),p->{throw new AssertionError();});
            try {stage.toCompletableFuture().join();throw new AssertionError();}
            catch(CompletionException failure){assert failure.getCause()==e;}
        }
        case "Route" -> {assert Host.run("key").equals("KEY");}
        case "Labels" -> {
            var b=new LabelsBuilder();b.add("a");var l=b.finish();b.add("b");
            assert l.values().equals(List.of("a"));
        }
        case "Filter" -> {
            assert !Filter.accepts(null,s->{throw new AssertionError();});
            assert !Filter.accepts("",s->{throw new AssertionError();});
            assert Filter.accepts("x",s->true);
        }
        case "View" -> {
            var v=View.display(List.of(old,gone)); assert v.equals(List.of(new View("key","old")));
            try {v.clear();throw new AssertionError();} catch(UnsupportedOperationException expected){}
        }
        default -> throw new AssertionError();
        }
    }
}
