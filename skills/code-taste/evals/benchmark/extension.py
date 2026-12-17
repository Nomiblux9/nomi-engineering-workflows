"""Exploratory set, kept out of the ten-task score."""
from suite import Case

BRIEF = """完善 Loader.get(key)，同一事件循环同键并发请求只发一次 fetch(key)，不同键独立。
每名调用者可以取消自己的等待，不影响其他人。失败向等待者透传且下次重试。成功值包括 None。
invalidate(key) 是同步方法，调用后新请求不得复用先前工作，已有等待者仍拿到自己的结果。
旧工作随后成功或失败都不能破坏新请求。fetch 是调用方提供的异步函数，无需支持多线程。"""
STARTER = """class Loader:
    def __init__(self, fetch):
        self.fetch = fetch

    async def get(self, key):
        return await self.fetch(key)

    def invalidate(self, key):
        pass
"""
TEST = """
import asyncio

async def exercise():
    calls = []
    async def fetch(key):
        fut = asyncio.get_running_loop().create_future()
        calls.append((key, fut))
        return await fut

    loader = Loader(fetch)
    async def launch(key, expected):
        task = asyncio.create_task(loader.get(key))
        for _ in range(8):
            await asyncio.sleep(0)
        assert len(calls) == expected, (key, expected, len(calls))
        return task
    a = await launch('a', 1)
    b = await launch('a', 1)
    c = await launch('b', 2)
    a.cancel()
    try:
        await a
    except asyncio.CancelledError:
        pass
    else:
        assert False
    calls[1][1].set_result(0)
    assert await c == 0
    calls[0][1].set_result(None)
    assert await b is None
    n = 2
    if CACHE:
        assert await loader.get('a') is None
    else:
        n += 1
        fresh = await launch('a', n)
        calls[-1][1].set_result(1)
        assert await fresh == 1
    for stale_error in (True, False):
        loader.invalidate('x')
        old = await launch('x', n+1)
        loader.invalidate('x')
        new = await launch('x', n+2)
        n += 2
        if stale_error:
            calls[-2][1].set_exception(ValueError('stale'))
            try:
                await old
            except ValueError:
                pass
            else:
                assert False
        else:
            calls[-2][1].set_result(4)
            assert await old == 4
        peer = await launch('x', n)
        calls[-1][1].set_result(5)
        assert await peer == await new == 5
    broken = await launch('z', n+1)
    calls[-1][1].set_exception(LookupError('bad'))
    try:
        await broken
    except LookupError:
        pass
    else:
        assert False
    retry = await launch('z', n+2)
    calls[-1][1].set_result('ok')
    assert await retry == 'ok'

asyncio.run(asyncio.wait_for(exercise(), 2))
"""
EXTRA = {
    key: Case(3, not cache, BRIEF + tail, STARTER, TEST.replace('CACHE', str(cache)),
              '同键共享且取消隔离，旧任务无权清除或覆盖新一代，' +
              ('成功值在失效前可复用。' if cache else '不保留完成的结果。') +
              '避免永久按键积累辅助状态，关注无人等待时的失败处理。')
    for key, cache, tail in [
        ('cedar', False, '只合并进行中的请求，结束后再读需重新获取。'),
        ('dune', True, '成功结果一直复用到调用 invalidate 为止。'),
    ]
}
