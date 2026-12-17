import java.util.*;
class PlanCheck {
    static void reject(Runnable r) {
        try { r.run(); throw new AssertionError(); } catch(IllegalArgumentException ok){}
    }
    static void locked(Runnable r) {
        try { r.run(); throw new AssertionError(); } catch(UnsupportedOperationException ok){}
    }
    public static void main(String[] args) {
        var ids=new ArrayList<>(List.of(5,0,5));
        var one=new Stop("b",ids);
        var two=new Stop("B",List.of(7));
        var three=new Stop("b",List.of(3));
        var all=new ArrayList<>(List.of(one,two,three));
        var d=new Draft().append(one).append(two).append(three);
        var expected=List.of(new Stop("b",List.of(0,3,5)),two);
        switch(args[0]) {
        case "1" -> {assert d.publish().stops().equals(expected); assert new Schedule(all).stops().equals(expected);}
        case "2" -> {
            var a=d.publish(); var b=new Schedule(all);
            ids.clear(); all.clear(); d.append(new Stop("q",List.of(8)));
            assert a.stops().equals(expected) && b.stops().equals(expected);
        }
        case "3" -> {
            var p=d.publish();
            locked(()->p.stops().clear());
            locked(()->p.stops().get(0).slots().add(99));
            assert p.stops().equals(expected);
        }
        case "4" -> {
            reject(()->new Draft().publish()); reject(()->new Schedule(List.of()));
            for(var bad:List.of(new Stop(" \t",List.of(1)),new Stop("b",List.of()),new Stop("b",List.of(1,-1)))) {
                reject(()->new Schedule(List.of(one,bad)));
                reject(()->new Draft().append(one).append(bad).publish());
            }
        }
        case "5" -> {
            var p=d.publish(); ids.add(6);
            assert d.preview().get(0).slots().equals(List.of(5,0,5,6));
            assert p.stops().equals(expected);
            assert d.publish().stops().get(0).slots().equals(List.of(0,3,5,6));
            assert new Schedule(List.of(new Stop(" b ",List.of(0)),one)).stops().size()==2;
        }
        default -> throw new AssertionError();
        }
    }
}
