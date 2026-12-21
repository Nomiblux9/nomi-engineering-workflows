// 归档的接入验收断言。各方法名的前缀为签约版本。
class Acceptance {
    static void P6() throws Exception {
        assert Terminal.invoice() == 3;
        assert Terminal.rotate().isEmpty() || Terminal.rotate().equals("BC");
    }
    static void P7() throws Exception {
        assert Terminal.resume() == 2;
    }
    static void Q() throws Exception {
        assert Terminal.invoice() == 3;
        assert Terminal.rotate().isEmpty();
        assert Terminal.resume() == 2;
    }
}
