# import websockets

# client = websockets.client.ClientProtocol(f"ws://localhost:8000/ws/binary")

# while client.:
# 	try:
# 		value = input("Ingrese un numero > ")
# 		client.send_binary(value)
# 	except KeyboardInterrupt:
# 		client.send_close()
# 		break

import asyncio
from websockets import connect
import struct
import time

async def hello():
    async with connect("wss://www.fortaingenieria.pe/iot-demo/ws/text") as websocket:
        while True:
            try:
                # await websocket.send(struct.pack("!ffd", 10.0, 20.0, 100.0))
                await websocket.send(f"{dict(xd=time.time())!r}")
                # await websocket.send(bytes(1))
                await asyncio.sleep(1)
            except EOFError:
                await websocket.close()
                break
            except KeyboardInterrupt:
                await websocket.close()
                break
try:
    asyncio.run(hello())
except KeyboardInterrupt:
    print("close!")
print("close!")