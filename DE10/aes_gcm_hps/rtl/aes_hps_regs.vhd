library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Fixed V2X packet accelerator: 32-byte AAD and 32-byte payload.
-- MMIO: 0 ID/control, 4 word index, 8 indexed data, 12 status.
-- Indexed words: key 0..3, IV 4..6, AAD 7..14, input 15..22,
-- expected tag 23..26; output 32..39; generated tag 40..43.
entity aes_hps_regs is
 port(clk,reset,read,write:in std_logic;
 address:in std_logic_vector(1 downto 0);
 writedata:in std_logic_vector(31 downto 0);
 byteenable:in std_logic_vector(3 downto 0);
 readdata:out std_logic_vector(31 downto 0);
 leds:out std_logic_vector(9 downto 0));
end;
architecture rtl of aes_hps_regs is
 component aes_gcm_core is
	PORT
	(
		clk :  IN  STD_LOGIC;
		rst :  IN  STD_LOGIC;
		start :  IN  STD_LOGIC;
		decrypt :  IN  STD_LOGIC;
		in_valid :  IN  STD_LOGIC;
		out_ready :  IN  STD_LOGIC;
		aad_bytes :  IN  STD_LOGIC_VECTOR(12 DOWNTO 0);
		data_in :  IN  STD_LOGIC_VECTOR(127 DOWNTO 0);
		iv :  IN  STD_LOGIC_VECTOR(95 DOWNTO 0);
		key :  IN  STD_LOGIC_VECTOR(127 DOWNTO 0);
		tag_in :  IN  STD_LOGIC_VECTOR(127 DOWNTO 0);
		text_bytes :  IN  STD_LOGIC_VECTOR(12 DOWNTO 0);
		ready :  OUT  STD_LOGIC;
		in_ready :  OUT  STD_LOGIC;
		out_valid :  OUT  STD_LOGIC;
		out_last :  OUT  STD_LOGIC;
		done :  OUT  STD_LOGIC;
		auth_ok :  OUT  STD_LOGIC;
		data_out :  OUT  STD_LOGIC_VECTOR(127 DOWNTO 0);
		out_bytes :  OUT  STD_LOGIC_VECTOR(4 DOWNTO 0);
		tag_out :  OUT  STD_LOGIC_VECTOR(127 DOWNTO 0)
	);
end component;
 signal inputs:std_logic_vector(863 downto 0);
 signal outputs:std_logic_vector(255 downto 0);
 signal saved_tag:std_logic_vector(127 downto 0);
 signal index_q:std_logic_vector(5 downto 0);
 signal busy,finished,accepted,decrypt_q,start_q,reset_q:std_logic;
 signal ready,in_ready,out_valid,out_last,done,auth_ok,in_valid:std_logic;
 signal input_count:std_logic_vector(2 downto 0);
 signal output_count:std_logic_vector(1 downto 0);
 signal data_in,data_out,tag_out:std_logic_vector(127 downto 0);
 signal out_bytes:std_logic_vector(4 downto 0);
 signal core_reset:std_logic;
 signal status:std_logic_vector(31 downto 0);
begin
 core_reset<=reset or reset_q;
 status<=(31 downto 4=>'0') & ready & accepted & finished & busy;
 leds<="000000" & ready & accepted & finished & busy;
 in_valid<='1' when busy='1' and unsigned(input_count)<4 else '0';
 with input_count select data_in<=
 inputs(639 downto 512) when "000",
 inputs(511 downto 384) when "001",
 inputs(383 downto 256) when "010",
 inputs(255 downto 128) when others;
 core:aes_gcm_core port map(
 clk=>clk,rst=>core_reset,start=>start_q,decrypt=>decrypt_q,
 key=>inputs(863 downto 736),iv=>inputs(735 downto 640),
 aad_bytes=>"0000000100000",text_bytes=>"0000000100000",
 tag_in=>inputs(127 downto 0),data_in=>data_in,in_valid=>in_valid,
 out_ready=>'1',ready=>ready,in_ready=>in_ready,data_out=>data_out,
 out_valid=>out_valid,out_bytes=>out_bytes,out_last=>out_last,
 tag_out=>tag_out,done=>done,auth_ok=>auth_ok);
 process(clk) begin
 if rising_edge(clk) then
  start_q<='0';reset_q<='0';
  if reset='1' then
   inputs<=(others=>'0');outputs<=(others=>'0');saved_tag<=(others=>'0');
   index_q<=(others=>'0');input_count<=(others=>'0');output_count<=(others=>'0');
   busy<='0';finished<='0';accepted<='0';decrypt_q<='0';readdata<=(others=>'0');
  else
   if read='1' then
    readdata<=(others=>'0');
    case address is
     when "00"=>readdata<=x"AE5C0001";
     when "01"=>readdata<=(31 downto 6=>'0') & index_q;
     when "11"=>readdata<=status;
     when others=>
      if unsigned(index_q)<27 and busy='0' then
       readdata<=inputs(863-to_integer(unsigned(index_q))*32 downto 832-to_integer(unsigned(index_q))*32);
      elsif unsigned(index_q)>=32 and unsigned(index_q)<40 and finished='1' and accepted='1' then
       readdata<=outputs(255-(to_integer(unsigned(index_q))-32)*32 downto 224-(to_integer(unsigned(index_q))-32)*32);
      elsif unsigned(index_q)>=40 and unsigned(index_q)<44 and finished='1' then
       readdata<=saved_tag(127-(to_integer(unsigned(index_q))-40)*32 downto 96-(to_integer(unsigned(index_q))-40)*32);
      end if;
    end case;
   end if;
   if busy='1' then
    if in_ready='1' and in_valid='1' then input_count<=std_logic_vector(unsigned(input_count)+1);end if;
    if out_valid='1' then
     if output_count="00" then outputs(255 downto 128)<=data_out;
     elsif output_count="01" then outputs(127 downto 0)<=data_out;end if;
     output_count<=std_logic_vector(unsigned(output_count)+1);
    end if;
    if done='1' then
     busy<='0';finished<='1';accepted<=auth_ok;saved_tag<=tag_out;
     inputs<=(others=>'0');
     if auth_ok='0' then outputs<=(others=>'0');end if;
    end if;
   end if;
   if write='1' then
    if address="01" and byteenable(0)='1' then index_q<=writedata(5 downto 0);
    elsif address="10" and busy='0' and unsigned(index_q)<27 then
     for b in 0 to 3 loop
      if byteenable(b)='1' then
       inputs(839-to_integer(unsigned(index_q))*32+b*8 downto 832-to_integer(unsigned(index_q))*32+b*8)<=writedata(b*8+7 downto b*8);
      end if;
     end loop;
    elsif address="00" and byteenable(0)='1' then
     if writedata(2)='1' then
      reset_q<='1';busy<='0';finished<='0';accepted<='0';inputs<=(others=>'0');outputs<=(others=>'0');saved_tag<=(others=>'0');
     elsif writedata(0)='1' and busy='0' and ready='1' then
      start_q<='1';decrypt_q<=writedata(1);busy<='1';finished<='0';accepted<='0';
      input_count<=(others=>'0');output_count<=(others=>'0');outputs<=(others=>'0');saved_tag<=(others=>'0');
     end if;
    end if;
   end if;
  end if;
 end if;
 end process;
end;
