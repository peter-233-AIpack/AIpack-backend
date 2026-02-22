import asyncio


async def test():
    task1 = asyncio.create_task(test2("test1"))
    task2 = asyncio.create_task(test2("test2"))
    task3 = asyncio.create_task(test2("test3"))

    print("main loop")
    await task2
    await task1
    await task3

async def test2(name: str):
    for i in range(10):
        print(f"{name} {i}")
    await asyncio.sleep(1)
    for i in range(10):
        print(f"{name} {i}")


if __name__ == "__main__":
    asyncio.run(test())
