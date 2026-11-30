"""Version 1 wire format. Big endian. This is NOT an ETSI CAM/DENM encoding."""
import struct
import time

HEADER = struct.Struct('!4sBBHIIQQ')
PAYLOAD = struct.Struct('!iiHHhHHBBIQ')
MAGIC = b'V2X1'
FRAME_SIZE = 80
MAX_SEQUENCE = (1 << 63) - 1
AWARENESS, HAZARD, RECEIPT, STATUS, STATION = 1, 2, 3, 4, 5
KINDS = (AWARENESS, HAZARD, RECEIPT, STATUS, STATION)
FIELDS = ('latitude_e7', 'longitude_e7', 'speed_cms', 'heading_cdeg',
          'acceleration_cms2', 'obstacle_cm', 'hazard', 'role', 'flags',
          'reference_sender', 'reference_sequence')

# Car status (kind 4): what the car itself measures and decides, in the same 32 bytes.
# "Not available" values: 65535 / -32768. closest_sensor: 0 none, 1 left-front,
# 2 left-rear, 3 right-front, 4 right-rear, 5 rear (16 Nov wiring CH1..CH5).
STATUS_PAYLOAD = struct.Struct('!HBBBBBBhhBBBBB15x')
STATUS_FIELDS = ('closest_cm', 'closest_sensor', 'steering_deg', 'pwm', 'direction',
                 'drive_mode', 'lane_valid', 'lane_offset_milli', 'lane_heading_ddeg',
                 'sign', 'throttled', 'camera_on', 'role', 'flags')
SENSORS = ('none', 'left-front', 'left-rear', 'right-front', 'right-rear', 'rear')
DIRECTIONS = ('stopped', 'forward', 'reverse')
DRIVE_MODES = ('manual', 'following lane', 'following one boundary', 'paused',
               'backing up', 'automatic stopped', 'parking')
# Index of what the sign detector currently sees.
SIGNS = ('none', 'red light', 'yellow light', 'green light', 'stop sign',
         'speed 40', 'speed 60', 'speed 100', 'speed 120',
         'speed 10', 'speed 20', 'speed 30', 'speed 50', 'speed 70', 'speed 80', 'speed 90',
         'speed 110', 'speed 130', 'bump', 'parking')


def status_value(role=1, **fields):
    """Car status with every field defaulting to 'not available' / off."""
    value = dict(closest_cm=65535, closest_sensor=0, steering_deg=255, pwm=0, direction=0,
                 drive_mode=0, lane_valid=255, lane_offset_milli=-32768,
                 lane_heading_ddeg=-32768, sign=0, throttled=255, camera_on=0,
                 role=role, flags=0)
    if set(fields) - set(value):
        raise ValueError('Unknown status field')
    value.update(fields)
    encode_status(value)
    return value


def encode_status(value):
    if set(value) != set(STATUS_FIELDS) or any(type(value[k]) is not int for k in STATUS_FIELDS):
        raise ValueError('Status fields must be exact integer schema')
    uint(value['closest_cm'], 16, 'closest_cm')
    for name, high in (('closest_sensor', len(SENSORS)-1), ('steering_deg', 255), ('pwm', 255),
                       ('direction', len(DIRECTIONS)-1), ('drive_mode', len(DRIVE_MODES)-1),
                       ('sign', len(SIGNS)-1), ('throttled', 255), ('camera_on', 1),
                       ('flags', 255)):
        if not 0 <= uint(value[name], 8, name) <= high:
            raise ValueError('Invalid ' + name)
    if (value['closest_cm'] == 65535) != (value['closest_sensor'] == 0):
        raise ValueError('Closest distance and sensor must both be set or both be absent')
    if value['lane_valid'] not in (0, 1, 255) or value['role'] not in (1, 2):
        raise ValueError('Invalid lane_valid/role')
    for name in ('lane_offset_milli', 'lane_heading_ddeg'):
        if type(value[name]) is not int or not -32768 <= value[name] <= 32767:
            raise ValueError('Invalid ' + name)
    return STATUS_PAYLOAD.pack(*(value[k] for k in STATUS_FIELDS))


# Station status (kind 5): what the station knows and announces to the car.
# Location: latitude/longitude x 1e7 (-2147483648 = not available).
STATION_PAYLOAD = struct.Struct('!iiBHBBBBHBB13x')
STATION_FIELDS = ('latitude_e7', 'longitude_e7', 'location_source', 'location_accuracy_m',
                  'road_warning', 'zone_speed_pwm', 'traffic_light', 'fpga_ok',
                  'verified_count', 'role', 'flags')
LOCATION_SOURCES = ('not available', 'laptop location service', 'fixed (entered)')
ROAD_WARNINGS = ('none', 'road works', 'accident', 'obstacle on road', 'slippery road')
TRAFFIC_LIGHTS = ('none', 'red', 'yellow', 'green')


def station_value(role=2, **fields):
    value = dict(latitude_e7=-2147483648, longitude_e7=-2147483648, location_source=0,
                 location_accuracy_m=65535, road_warning=0, zone_speed_pwm=0,
                 traffic_light=0, fpga_ok=0, verified_count=0, role=role, flags=0)
    if set(fields) - set(value):
        raise ValueError('Unknown station field')
    value.update(fields)
    encode_station(value)
    return value


def encode_station(value):
    if set(value) != set(STATION_FIELDS) or any(type(value[k]) is not int for k in STATION_FIELDS):
        raise ValueError('Station fields must be exact integer schema')
    lat, lon = value['latitude_e7'], value['longitude_e7']
    if (lat == -2147483648) != (lon == -2147483648) or (lat == -2147483648) != (value['location_source'] == 0):
        raise ValueError('Location, coordinates and source must all be set or all be absent')
    if lat != -2147483648 and not (-900000000 <= lat <= 900000000 and -1800000000 <= lon <= 1800000000):
        raise ValueError('Invalid coordinates')
    uint(value['location_accuracy_m'], 16, 'location_accuracy_m')
    uint(value['verified_count'], 16, 'verified_count')
    for name, high in (('location_source', len(LOCATION_SOURCES)-1), ('road_warning', len(ROAD_WARNINGS)-1),
                       ('zone_speed_pwm', 255), ('traffic_light', len(TRAFFIC_LIGHTS)-1),
                       ('fpga_ok', 1), ('flags', 255)):
        if not 0 <= uint(value[name], 8, name) <= high:
            raise ValueError('Invalid ' + name)
    if value['role'] not in (1, 2):
        raise ValueError('Invalid role')
    return STATION_PAYLOAD.pack(*(value[k] for k in STATION_FIELDS))


def now_ms():
    return int(time.time() * 1000)


def uint(value, bits, name):
    if type(value) is not int or not 0 <= value < 1 << bits:
        raise ValueError('Invalid ' + name)
    return value


def header(kind, key_id, sender, receiver, sequence, timestamp_ms):
    if kind not in KINDS:
        raise ValueError('Unknown message type')
    for name, value, bits in (('key_id',key_id,16), ('sender',sender,32),
                             ('receiver',receiver,32), ('sequence',sequence,63),
                             ('timestamp_ms',timestamp_ms,64)):
        uint(value,bits,name)
    if not sender or not receiver or sender == receiver or not sequence:
        raise ValueError('Invalid identity/sequence')
    return HEADER.pack(MAGIC,1,kind,key_id,sender,receiver,sequence,timestamp_ms)


def parse_header(raw):
    if len(raw) != HEADER.size:
        raise ValueError('Header must be 32 bytes')
    magic,version,kind,key_id,sender,receiver,sequence,stamp = HEADER.unpack(raw)
    if magic != MAGIC or version != 1:
        raise ValueError('Wrong protocol/version')
    header(kind,key_id,sender,receiver,sequence,stamp)
    return dict(kind=kind,key_id=key_id,sender=sender,receiver=receiver,
                sequence=sequence,timestamp_ms=stamp)


def iv_for(raw_header):
    h = parse_header(raw_header)
    return struct.pack('!IQ',h['sender'],h['sequence'])


def telemetry(role=1, synthetic=False, **measurements):
    """Missing sensors are unavailable, never invented or converted from PWM."""
    value = dict(latitude_e7=-2147483648, longitude_e7=-2147483648,
                 speed_cms=65535,heading_cdeg=65535,acceleration_cms2=-32768,
                 obstacle_cm=65535,hazard=0,role=role,flags=128 if synthetic else 0,
                 reference_sender=0,reference_sequence=0)
    allowed = set(value) - {'flags','role'}
    if set(measurements) - allowed:
        raise ValueError('Unknown measurement')
    value.update(measurements)
    for bit, fields in ((1,('latitude_e7','longitude_e7')), (2,('speed_cms',)),
                       (4,('heading_cdeg',)), (8,('acceleration_cms2',)),
                       (16,('obstacle_cm',))):
        if any(f in measurements for f in fields):
            if not all(f in measurements for f in fields):
                raise ValueError('Position requires both coordinates')
            value['flags'] |= bit
    encode_payload(value)
    return value


def encode_payload(value):
    if set(value) == set(STATUS_FIELDS):
        return encode_status(value)
    if set(value) == set(STATION_FIELDS):
        return encode_station(value)
    if set(value) != set(FIELDS) or any(type(value[k]) is not int for k in FIELDS):
        raise ValueError('Payload fields must be exact integer schema')
    flags=uint(value['flags'],8,'flags')
    if value['role'] not in (1,2) or value['hazard'] not in (0,1,2,3):
        raise ValueError('Unknown role/hazard')
    for bit,field,low,high,unknown in (
        (1,'latitude_e7',-900000000,900000000,-2147483648),
        (1,'longitude_e7',-1800000000,1800000000,-2147483648),
        (2,'speed_cms',0,65534,65535),(4,'heading_cdeg',0,35999,65535),
        (8,'acceleration_cms2',-32767,32767,-32768),
        (16,'obstacle_cm',0,65534,65535)):
        x=value[field]
        if (flags & bit and not low<=x<=high) or (not flags & bit and x!=unknown):
            raise ValueError('Validity flag/range mismatch: '+field)
    if flags & 64 and not flags & 32:
        raise ValueError('Brake-active requires brake-known')
    uint(value['reference_sender'],32,'reference_sender')
    uint(value['reference_sequence'],63,'reference_sequence')
    return PAYLOAD.pack(*(value[k] for k in FIELDS))


def decode_payload(raw, kind):
    if len(raw)!=32:
        raise ValueError('Payload must be 32 bytes')
    if kind==STATION:
        if raw[19:]!=bytes(13):
            raise ValueError('Reserved station bytes must be zero')
        value=dict(zip(STATION_FIELDS,STATION_PAYLOAD.unpack(raw)))
        encode_station(value)
        return value
    if kind==STATUS:
        if raw[17:]!=bytes(15):
            raise ValueError('Reserved status bytes must be zero')
        value=dict(zip(STATUS_FIELDS,STATUS_PAYLOAD.unpack(raw)))
        encode_status(value)
        return value
    value=dict(zip(FIELDS,PAYLOAD.unpack(raw)))
    encode_payload(value)
    if kind==HAZARD and not value['hazard']:
        raise ValueError('Hazard message requires hazard code')
    if kind!=HAZARD and value['hazard']:
        raise ValueError('Hazard code outside hazard message')
    if kind==RECEIPT:
        if not value['reference_sender'] or not value['reference_sequence']:
            raise ValueError('Receipt requires message reference')
    elif value['reference_sender'] or value['reference_sequence']:
        raise ValueError('Reference only allowed for receipt')
    return value


def split_frame(frame):
    if len(frame)!=FRAME_SIZE:
        raise ValueError('Wireless frame must be exactly 80 bytes')
    parse_header(frame[:32])
    return frame[:32],frame[32:64],frame[64:]
