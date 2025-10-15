from pymodbus.client.sync import ModbusSerialClient
from pymodbus.server.sync import StartTcpServer
from pymodbus.datastore import ModbusSlaveContext, ModbusServerContext
from pymodbus.device import ModbusDeviceIdentification
import threading
import time
import logging

# ---------- Cấu hình ----------
RTU_PORT = "COM2"
RTU_BAUDRATE = 9600
RTU_SLAVE_ID = 1
RTU_TIMEOUT = 1
TCP_IP = "127.0.0.1"
TCP_PORT = 502
UPDATE_INTERVAL = 0.5

# ---------- Setup logging ----------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------- Kết nối RTU ----------
rtu_client = ModbusSerialClient(
    method='rtu',
    port=RTU_PORT,
    baudrate=RTU_BAUDRATE,
    timeout=RTU_TIMEOUT,
    parity='N',
    stopbits=1,
    bytesize=8
)

# ---------- TCP server context ----------
store = ModbusSlaveContext(zero_mode=True)
context = ModbusServerContext(slaves={RTU_SLAVE_ID: store}, single=False)

# ---------- Register ranges ----------
register_ranges = [
    (0, 10, 'hr'),  # holding register 0-9
    (20, 5, 'hr'),  # holding register 20-24
    (0, 8, 'ir'),   # input register 0-7
]

def update_rtu_to_tcp():
    """Cập nhật dữ liệu từ RTU sang TCP"""
    while True:
        if not rtu_client.connect():
            logger.warning("Không kết nối được RTU, thử lại sau 5s")
            time.sleep(5)
            continue
            
        try:
            slave = context[RTU_SLAVE_ID]
            for start, count, rtype in register_ranges:
                if rtype == 'hr':
                    rr = rtu_client.read_holding_registers(start, count, unit=RTU_SLAVE_ID)
                    if not rr.isError():
                        slave.setValues(3, start, rr.registers)
                elif rtype == 'ir':
                    rr = rtu_client.read_input_registers(start, count, unit=RTU_SLAVE_ID)
                    if not rr.isError():
                        slave.setValues(4, start, rr.registers)
                elif rtype == 'co':
                    rr = rtu_client.read_coils(start, count, unit=RTU_SLAVE_ID)
                    if not rr.isError():
                        slave.setValues(1, start, rr.bits)
                elif rtype == 'di':
                    rr = rtu_client.read_discrete_inputs(start, count, unit=RTU_SLAVE_ID)
                    if not rr.isError():
                        slave.setValues(2, start, rr.bits)
        except Exception as e:
            logger.error(f"Lỗi đọc RTU: {e}")
            
        time.sleep(UPDATE_INTERVAL)

# ---------- Chạy thread cập nhật ----------
thread = threading.Thread(target=update_rtu_to_tcp, daemon=True)
thread.start()

# ---------- Device identity ----------
identity = ModbusDeviceIdentification()
identity.VendorName = 'MyGateway'
identity.ProductCode = 'MG'
identity.VendorUrl = 'http://example.com'
identity.ProductName = 'Modbus RTU to TCP Gateway'
identity.ModelName = 'RTU2TCP'
identity.MajorMinorRevision = '1.0'

# ---------- Chạy TCP server ----------
logger.info(f"Modbus TCP server đang chạy trên {TCP_IP}:{TCP_PORT}")
try:
    StartTcpServer(context, identity=identity, address=(TCP_IP, TCP_PORT))
except KeyboardInterrupt:
    logger.info("Đang dừng server...")
    rtu_client.close()