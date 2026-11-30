library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.gcm_pkg.all;
-- Capture input, XOR with AES(counter), zero unused byte lanes.
-- GHASH must receive CIPHERTEXT for both encryption and decryption.
entity gcm_payload is
 port(clk,rst,load_data,decrypt: in std_logic;
 valid_bytes: in std_logic_vector(4 downto 0);
 data_in,aes_result: in block128; result_block,cipher_block: out block128);
end;
architecture rtl of gcm_payload is signal pending,transformed: block128;
begin
 transformed<=pad_block(pending xor aes_result,valid_bytes);
 result_block<=transformed;
 cipher_block<=pending when decrypt='1' else transformed;
 process(clk,rst) begin
  if rst='1' then pending<=(others=>'0');
  elsif rising_edge(clk) then
   if load_data='1' then pending<=pad_block(data_in,valid_bytes);end if;
  end if;
 end process;
end;
