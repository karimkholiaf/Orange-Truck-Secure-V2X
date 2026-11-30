"""Functional schedule matching initial, normal and final AES rounds."""
def round_schedule():
    yield 0, ('add_round_key',)
    for index in range(1,10):
        yield index, ('sub_bytes','shift_rows','mix_columns','add_round_key')
    yield 10, ('sub_bytes','shift_rows','add_round_key')

