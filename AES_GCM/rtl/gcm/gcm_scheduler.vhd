library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.gcm_pkg.all;
-- scheduling, lengths, and ready/valid handshakes.
entity gcm_scheduler is
  port(clk,rst,start,in_valid,out_ready,out_last : in std_logic;
       aes_done,hash_done,tag_match : in std_logic;
       aad_bytes,text_bytes : in std_logic_vector(12 downto 0);
       data_in,cipher_block : in block128;
       ready,in_ready,done,load,aes_start : out std_logic;
       aes_select : out std_logic_vector(1 downto 0);
       load_h,load_mask,load_data,write_en : out std_logic;
       hash_start,load_tag,verify,emit : out std_logic;
       valid_bytes : out std_logic_vector(4 downto 0);
       hash_block : out block128);
end;
architecture rtl of gcm_scheduler is
  constant IDLE:std_logic_vector(4 downto 0):="00000";
constant H_START:std_logic_vector(4 downto 0):="00001";
constant H_WAIT:std_logic_vector(4 downto 0):="00010";
constant MASK_START:std_logic_vector(4 downto 0):="00011";
constant MASK_WAIT:std_logic_vector(4 downto 0):="00100";
constant AAD_INPUT:std_logic_vector(4 downto 0):="00101";
constant AAD_HASH_WAIT:std_logic_vector(4 downto 0):="00110";
constant TEXT_INPUT:std_logic_vector(4 downto 0):="00111";
constant CTR_START:std_logic_vector(4 downto 0):="01000";
constant CTR_WAIT:std_logic_vector(4 downto 0):="01001";
constant TEXT_HASH_WAIT:std_logic_vector(4 downto 0):="01010";
constant LENGTH_START:std_logic_vector(4 downto 0):="01011";
constant LENGTH_WAIT:std_logic_vector(4 downto 0):="01100";
constant VERIFY_TAG:std_logic_vector(4 downto 0):="01101";
constant EMIT_DATA:std_logic_vector(4 downto 0):="01110";
constant FINISH:std_logic_vector(4 downto 0):="01111";
  signal state : std_logic_vector(4 downto 0);
  signal alen,tlen,arem,trem : std_logic_vector(12 downto 0);
begin
  ready<='1' when state=IDLE and unsigned(aad_bytes)<=4096 and unsigned(text_bytes)<=4096 else '0';
  load<=start when state=IDLE and unsigned(aad_bytes)<=4096 and unsigned(text_bytes)<=4096 else '0';
  in_ready<='1' when state=AAD_INPUT or state=TEXT_INPUT else '0';
  aes_start<='1' when state=H_START or state=MASK_START or state=CTR_START else '0';
  aes_select<="00" when state=H_START else "01" when state=MASK_START else "10";
  load_h<=aes_done when state=H_WAIT else '0';
  load_mask<=aes_done when state=MASK_WAIT else '0';
  load_data<=in_valid when state=TEXT_INPUT else '0';
  write_en<=aes_done when state=CTR_WAIT else '0';
  load_tag<=hash_done when state=LENGTH_WAIT else '0';
  verify<='1' when state=VERIFY_TAG else '0';
  emit<='1' when state=EMIT_DATA else '0';
  valid_bytes<=block_bytes(trem);
  process(clk,rst)
    variable n : std_logic_vector(4 downto 0);
  begin
    if rst='1' then
      state<=IDLE; done<='0'; hash_start<='0'; hash_block<=(others=>'0');
      alen<=(others=>'0'); tlen<=(others=>'0'); arem<=(others=>'0'); trem<=(others=>'0');
    elsif rising_edge(clk) then
      done<='0'; hash_start<='0';
      case state is
        when IDLE =>
          if start='1' and unsigned(aad_bytes)<=4096 and unsigned(text_bytes)<=4096 then
            alen<=aad_bytes; arem<=aad_bytes; tlen<=text_bytes; trem<=text_bytes;
            state<=H_START;
          end if;
        when H_START => state<=H_WAIT;
        when H_WAIT => if aes_done='1' then state<=MASK_START; end if;
        when MASK_START => state<=MASK_WAIT;
        when MASK_WAIT =>
          if aes_done='1' then
            if unsigned(arem)>0 then state<=AAD_INPUT;
            elsif unsigned(trem)>0 then state<=TEXT_INPUT;
            else state<=LENGTH_START; end if;
          end if;
        when AAD_INPUT =>
          if in_valid='1' then
            n:=block_bytes(arem); hash_block<=pad_block(data_in,n);
            hash_start<='1'; arem<=std_logic_vector(unsigned(arem)-resize(unsigned(n),13)); state<=AAD_HASH_WAIT;
          end if;
        when AAD_HASH_WAIT =>
          if hash_done='1' then
            if unsigned(arem)>0 then state<=AAD_INPUT;
            elsif unsigned(trem)>0 then state<=TEXT_INPUT;
            else state<=LENGTH_START; end if;
          end if;
        when TEXT_INPUT =>
          if in_valid='1' then state<=CTR_START; end if;
        when CTR_START => state<=CTR_WAIT;
        when CTR_WAIT =>
          if aes_done='1' then
            hash_block<=cipher_block; hash_start<='1';
            trem<=std_logic_vector(unsigned(trem)-resize(unsigned(block_bytes(trem)),13)); state<=TEXT_HASH_WAIT;
          end if;
        when TEXT_HASH_WAIT =>
          if hash_done='1' then
            if unsigned(trem)>0 then state<=TEXT_INPUT; else state<=LENGTH_START; end if;
          end if;
        when LENGTH_START =>
          hash_block<=std_logic_vector(shift_left(resize(unsigned(alen),64),3)) &
                      std_logic_vector(shift_left(resize(unsigned(tlen),64),3));
          hash_start<='1'; state<=LENGTH_WAIT;
        when LENGTH_WAIT => if hash_done='1' then state<=VERIFY_TAG; end if;
        when VERIFY_TAG =>
          if tag_match='1' and unsigned(tlen)>0 then state<=EMIT_DATA;
          else state<=FINISH; end if;
        when EMIT_DATA =>
          if out_ready='1' and out_last='1' then state<=FINISH; end if;
        when FINISH => done<='1'; state<=IDLE;
        when others => state<=IDLE;
      end case;
    end if;
  end process;
end;
