import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;
class FeedCheck {
    static Row row(String id,long tick,long rev,boolean hidden) {
        return new Row("t",id,tick,rev,hidden,id+rev,"internal");
    }
    static final List<Row> data = List.of(
        row("c",4,1,false), row("d",9,1,false), row("a",7,1,false),
        new Row("x","a",1,99,false,"foreign","secret"), row("b",4,3,false),
        row("a",2,2,false), row("d",10,2,true), row("b",8,2,true));
    static final Card A=new Card("a",2,"a2"), B=new Card("b",4,"b3"), C=new Card("c",4,"c1");
    public static void main(String[] args) {
        var calls=new AtomicInteger();
        Store s=()->{calls.incrementAndGet(); return data;};
        Feed f=new Feed(s);
        switch(args[0]) {
        case "1" -> {
            try {f.page("t",null,0); throw new AssertionError();} catch(IllegalArgumentException ok){}
            assert calls.get()==0;
            assert f.page("empty",null,1).equals(new Page(List.of(),null));
        }
        case "2" -> {
            assert f.page("t",null,3).equals(new Page(List.of(A,B,C),null));
            assert calls.get()==1;
        }
        case "3" -> {
            var first=f.page("t",null,2);
            assert first.equals(new Page(List.of(A,B),new Cursor(4,"b")));
            assert f.page("t",first.next(),1).equals(new Page(List.of(C),null));
            assert f.page("t",new Cursor(4,"a"),1).equals(new Page(List.of(B),new Cursor(4,"b")));
        }
        case "4" -> {
            var g=new Feed(()->List.of(row("x",Long.MAX_VALUE,1,false),row("y",Long.MIN_VALUE,2,false)));
            var p=g.page("t",null,Integer.MAX_VALUE);
            assert p.items().get(0).id().equals("y") && p.items().size()==2 && p.next()==null;
            assert f.page("t",new Cursor(4,"c"),9).items().isEmpty();
        }
        case "5" -> {
            assert f.legacy("t").equals(List.of(C,new Card("d",9,"d1"),new Card("a",7,"a1"),B,A));
            assert f.page("t",new Cursor(3,"z"),10).items().equals(List.of(B,C));
        }
        default -> throw new AssertionError();
        }
    }
}
