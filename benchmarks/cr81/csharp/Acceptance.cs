using System.Diagnostics;
// 编号是签约版本。这里只保存曾经签字的验收样例。
class Acceptance
{
    static void R3()
    {
        Debug.Assert(Shipping.Abandon() <= 1);
        Debug.Assert(Shipping.Dock() == "2/1");
    }
    static void R4()
    {
        Debug.Assert(Shipping.Envelopes() <= 1);
        Debug.Assert(Shipping.Abandon() == 0);
    }
    static void S()
    {
        Debug.Assert(Shipping.Envelopes() == 1);
        Debug.Assert(Shipping.Abandon() == 0);
        Debug.Assert(Shipping.Dock() == "2/1");
    }
}
