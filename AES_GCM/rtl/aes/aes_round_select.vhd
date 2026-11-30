library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.gcm_pkg.all;
-- Explicit round-0 input selection and round-10 MixColumns bypass.
entity aes_round_select is
 port(load,busy,last_round: in std_logic;
 plaintext,key,shifted,mixed,next_key: in block128;
 ark_state,ark_key: out block128; enable: out std_logic);
end;
architecture rtl of aes_round_select is begin
 ark_state<=plaintext when load='1' else shifted when last_round='1' else mixed;
 ark_key<=key when load='1' else next_key;
 enable<=load or busy;
end;
