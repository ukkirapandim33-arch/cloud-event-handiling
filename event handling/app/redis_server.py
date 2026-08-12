import logging
from fakeredis import TcpFakeServer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("redis_server")

def start_server():
    server_address = ("127.0.0.1", 6379)
    logger.info(f"Starting local Redis TCP server on {server_address[0]}:{server_address[1]}...")
    server = TcpFakeServer(server_address)
    server.serve_forever()

if __name__ == "__main__":
    start_server()
