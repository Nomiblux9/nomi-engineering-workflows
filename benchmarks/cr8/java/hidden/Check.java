import java.util.*;

public class Check {
    public static void main(String[] args) {
        var edition = Catalog.display(List.of(new Catalog.Edition("A",1,true),new Catalog.Edition("A",2,false)));
        var top = Catalog.section(List.of(new Catalog.Entry("Z",9), new Catalog.Entry("A",9)),1);
        var labels = Catalog.badges(List.of(new Catalog.Label("X","精选"),new Catalog.Label("Y","精选")));
        var digest = Catalog.digest(List.of(List.of("A","B","A"),List.of("A","C")));
        System.out.println(edition.map(v -> Long.toString(v.version())).orElse("empty"));
        System.out.println(top.get(0).code());
        System.out.println(labels.size());
        System.out.println(String.join("",digest));
    }
}
