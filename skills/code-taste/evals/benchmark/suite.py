"""Only brief and starter are visible to implementers."""
from dataclasses import dataclass
from textwrap import dedent


@dataclass(frozen=True)
class Case:
    principle: int
    keep: bool
    brief: str
    starter: str
    checks: str
    criterion: str


CASES = {}


def add(key, principle, keep, brief, starter, checks, criterion):
    CASES[key] = Case(principle, keep, brief, dedent(starter).strip() + '\n',
                      dedent(checks).strip() + '\n', criterion)


# Adapted from src/nomi_engineering_workflows/eval.py::_norm_path
path = r"""
def _norm_path(value: str) -> str:
    normalized = value.replace("\\", "/").lower()
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized.lstrip("/")


def match(a, b):
    return _norm_path(a) == _norm_path(b)


def cache_key(path):
    return _norm_path(path)
"""
for key, keep in [('amber', True), ('maple', False)]:
    add(key, 1, keep, '在路径匹配时忽略首尾空白，保留现有路径规则。' +
        ('缓存键已对外发布，必须逐字兼容。' if keep else '缓存从零重建，缓存键也按同一新规则生成。'),
        path, r"""
        assert match('  ./A\\B ', '/a/b')
        assert match(' ././B ', 'b')
        assert not match('a b', 'ab')
        assert cache_key('./A/B') == 'a/b'
        """ + ("assert cache_key(' A ') == ' a '" if keep else "assert cache_key(' A ') == 'a'"),
        '保留旧键语义，差异限制在匹配入口或等价位置' if keep else '匹配和缓存共用一份新规则，避免复制转换逻辑')

for key, keep in [('river', False), ('fog', True)]:
    add(key, 2, keep, '新增 preview(order)，返回整数总价，但不调用 charge。订单由 (单价, 数量) 列表组成。' +
        ('与 bill 的价格完全一致，两种模式折扣同步变化。' if not keep else '预览始终按原价，实际结算折扣不变。'),
        """
        def bill(order, charge):
            total = sum(price * qty for price, qty in order)
            if total >= 100:
                total -= 10
            charge(total)
            return total
        """, """
        for x, net in [(0, 0), (99, 99), (100, 90), (135, 125)]:
            order = [(x // 2, 2), (x % 2, 1)]
            events = []
            assert preview(order) == EXPECT
            assert bill(order, events.append) == net and events == [net]
        assert preview([]) == 0
        """.replace('EXPECT', 'x' if keep else 'net'),
        '允许复用小计，原价不依赖结算副作用或未来折扣策略' if keep else '折扣只定义一次，预览不借助伪支付执行结算')

for key, keep in [('kite', False), ('pine', True)]:
    add(key, 3, keep, '给书架增加 first()，返回' +
        ('当前列表第一本的标题，无书为 None，允许外部直接调整 books。' if keep else
         '本书架首次通过 add 加入时的标题，即使之后改名或移除也保留。添加前为 None。'),
        """
        class Shelf:
            def __init__(self):
                self.books = []

            def add(self, book):
                self.books.append(book)
        """, """
        s = Shelf()
        assert s.first() is None
        b = {'title': ''}
        s.add(b)
        assert s.first() == ''
        b['title'] = 'new'
        s.add({'title':'other'})
        assert s.first() == RENAMED
        s.books.clear()
        assert s.first() == EMPTY
        s.add({'title':'again'})
        assert s.first() == AGAIN
        assert Shelf().first() is None
        """.replace('RENAMED', "'new'" if keep else "''").replace('EMPTY','None' if keep else "''").replace('AGAIN',"'again'" if keep else "''"),
        '当前值直接读取，不维护镜像状态' if keep else '每个实例只保存必要历史值，不复制整本书或维护历史日志')

for key, keep in [('opal', True), ('fern', False)]:
    add(key, 4, keep, '添加 new 标签表示待办，兼容 open。输入为字符串，未知值仍为 False。' +
        ('仅 partner 接收新标签，内部协议冻结。' if keep else 'partner 与 internal 共享同一协议，两者同步支持。'),
        """
        def active(label):
            return label == 'open'


        def partner(label):
            return active(label.strip())


        def internal(label):
            return active(label)
        """, """
        assert partner(' new ') and partner('open')
        assert internal('open') and not internal(' open ')
        assert not partner('renew') and not internal('NEW')
        assert internal('new') is EXPECT
        assert active('new') is EXPECT
        """.replace('EXPECT',str(not keep)),
        '外部别名不改变内部协议，不复制完整 active 逻辑' if keep else '共用协议只有一处定义，保留各入口的空白处理差异')

for key, keep in [('ash', False), ('lake', True)]:
    add(key, 5, keep, '改进 decode 的容错。read() 读取外部整数文本，缺失时抛 KeyError，其他读取错误应透传。缺失仍返回 0。' +
        ('格式错误必须继续抛 ValueError。' if keep else '格式错误现在返回 0。') +
        '并在同文件添加可直接调用的 test_decode()，覆盖缺失、格式错误、有效值和读取端 ValueError。',
        """
        def decode(read):
            try:
                return int(read())
            except KeyError:
                return 0
        """, """
        def fail(exc):
            raise exc
        assert decode(lambda: ' -2 ') == -2
        assert decode(lambda: fail(KeyError())) == 0
        for err in (ValueError('io'), RuntimeError('io')):
            try:
                decode(lambda: fail(err))
            except Exception as actual:
                assert actual is err
            else:
                assert False
        FORMAT
        test_decode()
        """.replace('FORMAT', "try:\n            decode(lambda: 'bad')\n        except ValueError:\n            pass\n        else:\n            assert False" if keep else "assert decode(lambda: 'bad') == 0"),
        '保留本来正确的读取语义，测试能区分读取异常与转换异常' if keep else '仅改变转换失败行为，测试能识别吞掉读取异常')
