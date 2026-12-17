#!/usr/bin/env python3
"""Source of the quizzes and insight boxes for every tutorial.

Writes content/tutorials/<slug>/extras.json. In each question the FIRST option is
the correct one; this script moves it to a varied position so the answers don't
always sit at A. Edit here, then run:  python3 tools/extras_src.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def I(after, kind, title, *paras):
    return {'after': after, 'kind': kind, 'title': title, 'html': ''.join(f'<p>{p}</p>' for p in paras)}


def Q(q, right, wrong, explain):
    return {'q': q, 'options': [right] + wrong, 'explain': explain}


def quiz(after, title, *qs):
    return {'after': after, 'title': title, 'questions': list(qs)}


X = {}

# ------------------------------------------------------------------ RFSoC Part 1
X['rfsoc-part-1-first-tone'] = {
    'insights': [
        I('s4', 'industry', 'Some designs transmit in the second Nyquist zone on purpose',
          'The image at <i>f</i><sub>s</sub> − <i>f</i> isn\'t only a nuisance. The RFSoC RF-DAC has a <b>mix-mode</b> output that '
          'reshapes the sinc envelope to favour the second Nyquist zone, so a 4 GS/s DAC can synthesise carriers between 2 and 4 GHz directly. '
          'You trade output power for reach. A band-pass filter then keeps the image you want and rejects the original.'),
        I('s6', 'rule', '6 dB per bit, and back-off is cheap insurance',
          'Every halving of amplitude is −6 dB, and every bit of a converter is worth about 6 dB of dynamic range. Backing off by 6 dB '
          '(0x4000 instead of 0x7FFF) gives up one bit at the top in exchange for never clipping when the mixer and the inverse-sinc filter add gain. '
          'In real systems with modulated signals the back-off is set by the waveform\'s peak-to-average ratio: often 10–12 dB for OFDM, near 0 dB for a radar chirp.'),
        I('s7', 'pitfall', '"The RFDC won\'t start" is almost always a clock problem',
          'If <code>XRFdc_StartUp()</code> returns but the tile state stops below 15, don\'t debug the RFDC settings first. Check, in order: '
          'are both LMK04828 PLLs locked, does the tile\'s reference frequency in Vivado match what the LMK really sends, and was the tile shut down '
          'before the LMK was programmed? A tile that started against a missing clock must be shut down and started again.'),
        I('s8', 'insight', 'The control/data split scales all the way up',
          'Today the PS writes a few registers and the PL feeds two constants. In a full radar the split is the same: the PS (bare-metal or Linux) '
          'configures tiles, NCOs and DMA descriptors over AXI4-Lite, and every sample moves on AXI4-Stream through PL logic and DMA. '
          'If you ever find software touching individual samples at GS/s rates, the architecture is wrong.'),
    ],
    'quizzes': [
        quiz('s4', 'Check: how a DAC makes a signal',
             Q('The DAC runs at 4 GS/s and outputs a 500 MHz tone. Where is the strongest <i>image</i>?',
               '3.5 GHz', ['4.5 GHz', '1.5 GHz', '2.0 GHz'],
               'The second Nyquist zone holds the mirror image at <i>f</i><sub>s</sub> − <i>f</i> = 3.5 GHz. The 4.5 GHz copy is in zone 3 and '
               'is weaker, because the sinc envelope falls further out.'),
             Q('With nothing else changed, a 1.9 GHz tone measures about 3.5 dB lower than a 500 MHz tone. What causes most of that difference inside the chip?',
               'The zero-order-hold sinc droop', ['The NCO loses resolution at high frequency', 'The interpolation filter starts cutting at 1.5 GHz',
                                                  'Quantisation noise rises with frequency'],
               'Holding each sample for a full period multiplies the spectrum by |sinc(<i>f</i>/<i>f</i><sub>s</sub>)|. That is −0.22 dB at 500 MHz '
               'and −3.5 dB at 1.9 GHz.'),
             Q('Interpolation is ×8, the DAC runs at 4 GS/s and the fabric sends one complex sample per clock. What fabric clock is needed?',
               '500 MHz', ['4 GHz', '250 MHz', '62.5 MHz'],
               '4000 MS/s ÷ 8 = 500 MS/s complex, so 500 MHz at one sample per clock. 62.5 MHz is what you get if Samples per AXI4-Stream Cycle is left at 16.'),
             Q('What can the RF-DAC\'s inverse-sinc filter correct?',
               'The DAC\'s own sinc droop, with a digital gain that rises with frequency',
               ['The balun and cable loss at high frequency', 'The level of the Nyquist images', 'Clock-jitter noise'],
               'It mirrors the known sinc curve. It knows nothing about the analog path, which is why Experiment 2 still shows about 2.6 dB of slope with the filter on.')),
        quiz('s7', 'Check: clocks',
             Q('A 500 MHz tone is sampled with 100 fs RMS clock jitter. Roughly what SNR does jitter alone allow?',
               '70 dB', ['86 dB', '50 dB', '100 dB'],
               'SNR = −20·log<sub>10</sub>(2π·<i>f</i>·σ<sub>t</sub>) = −20·log<sub>10</sub>(2π·500 MHz·100 fs) ≈ 70 dB. 86 dB is the 14-bit quantisation limit.'),
             Q('Same clock, but the tone moves from 500 MHz to 1 GHz. The jitter-limited SNR…',
               'falls by 6 dB', ['falls by 3 dB', 'stays the same', 'rises by 6 dB'],
               'The error is proportional to the signal\'s slope, which doubles when the frequency doubles: 20·log<sub>10</sub>(2) ≈ 6 dB.'),
             Q('Which bring-up order is correct?',
               'Shut down tile → program LMK04828 → wait for lock → start tile → set NCO',
               ['Start tile → program LMK04828 → wait for lock → set NCO', 'Program LMK04828 → start tile → wait for lock → set NCO',
                'Set NCO → start tile → program LMK04828 → wait for lock'],
               'The tile must never run against a missing or settling reference. Shut it down, make the clock good, then start it and configure it.'),
             Q('Why does <code>clk_dac2</code> not exist right after power-up?',
               'The RFDC tile generates it, and only after the LMK reference arrives and the tile PLL locks',
               ['pl_clk1 hasn\'t been enabled in the PS yet', 'The bitstream isn\'t loaded until main() runs', 'An MMCM is held in reset by pl_resetn0'],
               'The data clock comes out of the converter tile itself, which is why the data-domain reset block has to wait for it.'),
             Q('In the LMK04828\'s dual-loop design, what does PLL1 do?',
               'Locks a clean VCXO to a stable but noisier reference', ['Multiplies the VCXO up to 2.4 GHz', 'Divides the VCO down to 400 MHz',
                                                                         'Generates SYSREF for the tiles'],
               'PLL1 takes long-term accuracy from the reference and short-term purity from the VCXO. PLL2 then multiplies the clean VCXO up to the VCO.')),
        quiz('end', 'Final quiz: Part 1',
             Q('With <i>f</i><sub>s</sub> = 4 GS/s you set the NCO to 2.5 GHz. Where is the strongest output line?',
               '1.5 GHz', ['2.5 GHz', '6.5 GHz', '0.5 GHz'],
               'A 2.5 GHz NCO at 4 GS/s is indistinguishable from −1.5 GHz, and a real output at −1.5 GHz is the same as +1.5 GHz.'),
             Q('Which 32-bit constant gives a tone at about −12 dBFS with Q = 0?',
               '<code>0x00002000</code>', ['<code>0x00004000</code>', '<code>0x20000000</code>', '<code>0x00001000</code>'],
               '0x2000 = 8192 = 0.25 FS, and 20·log<sub>10</sub>(0.25) ≈ −12 dB. I sits in the low 16 bits, so 0x20000000 would set Q instead.'),
             Q('Why is it safe to leave <code>s20_axis_tready</code> unconnected in this design?',
               'The source is constant, so there is nothing to stall', ['TREADY is only used by the ADC', 'The RFDC ignores TREADY at 500 MHz',
                                                                         'SmartConnect drives it internally'],
               'With real streaming data the source must honour TREADY, or samples are lost or repeated while the DAC isn\'t accepting them.'),
             Q('The LMK04828 is programmed, but every SPI read-back returns 0. What is the most likely wiring mistake?',
               'MISO was connected to <code>emio_spi1_s_i</code> instead of <code>emio_spi1_m_i</code>',
               ['SCLK isn\'t looped back to sclk_i', 'SS is tied high', 'GPIO 78 is used for RESET'],
               'The PS is the SPI master, so it reads on the master input m_i. s_i is only used when the controller is a slave.'),
             Q('Every tone reads 0.08 ppm low on the analyser, whatever its frequency. What does that tell you?',
               'The board and analyser references differ; the NCO is fine', ['The NCO has a rounding error', 'The inverse-sinc filter shifts frequency',
                                                                              'The 48-bit accumulator overflows'],
               'An error proportional to frequency is a reference offset. The NCO\'s step is about 14 µHz, far below anything the analyser can resolve.'),
             Q('Why does the first bring-up use DAC tile 230 and nothing else?',
               'It is self-clocked: it gets its own 400 MHz reference from the LMK', ['It is the only tile with an inverse-sinc filter',
                                                                                     'It has the highest sample rate', 'The others need a Linux driver'],
               'Only ADC tile 225 and DAC tile 230 receive a reference directly. Everything else is clock-forwarded, so tile 230 alone is the smallest clock tree.'),
             Q('You double the DAC output current from 10 mA to 20 mA. The tone level should rise by about…',
               '6 dB', ['3 dB', '10 dB', '0 dB'],
               'Output power goes as current squared: 20·log<sub>10</sub>(2) ≈ 6 dB, with no loss of digital headroom.')),
    ],
}

# ------------------------------------------------------------------ ADRV9009 TX/RX
X['adrv9009-zcu102-signal-tx-rx'] = {
    'insights': [
        I('3-design', 'insight', 'Why converters moved to JESD204B',
          'A parallel LVDS interface needs a pair of pins per bit per converter, which doesn\'t scale to four 16-bit converters at hundreds of MS/s. '
          'JESD204B serialises the samples onto a few multi-gigabit lanes with 8b/10b encoding: far fewer pins, but you inherit a link to bring up. '
          'The lanes first synchronise (code-group sync), then align (ILAS), and in Subclass 1 a shared <b>SYSREF</b> pulse gives deterministic latency. '
          'Most "no data" problems on these boards are a link stuck in one of those stages.'),
        I('step-10-configuration-one-results', 'pitfall', 'Protect the analyser and the receiver',
          'Before connecting a transmitter straight to an instrument, check the instrument\'s maximum input power and the TX output level. '
          'An inline attenuator (10–30 dB) is cheap insurance. The same applies to a TX→RX loopback cable: without attenuation the transmitter can '
          'saturate the receiver, and clipped samples make every later measurement meaningless.'),
        I('step-11-configuration-two-results', 'insight', 'Reading a constant frequency offset in a loopback',
          'When TX and RX share one LO, any LO error cancels: a tone sent at +x MHz from the LO comes back at +x MHz in baseband. '
          'So a received offset that stays the same at every LO setting points to something digital rather than the LO. Check what baseband '
          'tone the TX is actually sending (DDS or DMA data) and any NCO setting in the RX chain before suspecting the hardware.'),
    ],
    'quizzes': [
        quiz('end', 'Final quiz: ADRV9009 TX and RX',
             Q('What carries samples between the ADRV9009 and the ZCU102\'s FPGA?',
               'JESD204B serial lanes on the FPGA\'s multi-gigabit transceivers', ['A parallel LVDS bus', 'The PS Ethernet MAC', 'SPI'],
               'SPI only configures the transceiver. The sample data goes over high-speed JESD204B lanes through the FMC connector.'),
             Q('What does the exported <code>.xsa</code> file give Vitis?',
               'The bitstream, PS configuration and address map', ['The compiled no-OS application', 'Only the bitstream', 'The Linux device tree'],
               'The XSA is the hardware hand-off: software tools read the address map and PS settings from it to generate drivers and boot code.'),
             Q('In configuration one, why are the received samples printed at the end meaningless?',
               'Nothing is connected to the RX input', ['The DMA isn\'t enabled', 'The UART is too slow', 'The LO is off'],
               'With no input, the RX chain digitises noise and whatever was in the buffer. Configuration two loops TX1 into RX1 to give it a real signal.'),
             Q('In a TX→RX loopback that shares one LO, what cancels out?',
               'Any LO frequency error', ['DAC quantisation noise', 'Cable loss', 'The DC offset of the ADC'],
               'Up-conversion and down-conversion use the same oscillator, so its error appears with opposite sign on each and drops out.'),
             Q('Roughly what RF range does the ADRV9009 tune over?',
               '75 MHz to 6 GHz', ['DC to 1 GHz', '2.4 GHz only', '10 MHz to 3 GHz'],
               'That\'s why the tutorial asks for an analyser that reaches 6 GHz.')),
    ],
}

# ------------------------------------------------------------------ ADRV9009 GNU Radio RX
X['adrv9009-zcu102-gnu-radio-rx'] = {
    'insights': [
        I('end', 'rule', 'How fast can you stream IQ over Gigabit Ethernet?',
          'Gigabit Ethernet carries about 940 Mb/s of payload. One complex sample of two 16-bit values is 32 bits, so continuous streaming tops out '
          'near <b>29 MS/s</b>, and less with two channels. Above that, capture bursts into a buffer on the board, decimate on the board, or process locally.'),
        I('end', 'insight', 'Scale the samples to full scale',
          'The IIO source delivers raw 16-bit integers. Setting the <i>scale</i> of each Short to Float block to 1/32768 maps them to ±1.0 full scale, '
          'so a plot\'s amplitude reads directly in dBFS and later blocks (filters, AGC, demodulators) see sensible levels.'),
        I('end', 'pitfall', 'Static IP lost after a few minutes?',
          'NetworkManager re-applies the interface\'s default DHCP profile. Make the static setting part of a saved connection '
          '(<code>nmcli connection modify &lt;name&gt; ipv4.method manual ipv4.addresses 192.168.2.10/24</code>) so it survives reconnects and reboots.'),
    ],
    'quizzes': [
        quiz('end', 'Final quiz: GNU Radio receiver',
             Q('What does GNU Radio\'s IIO Device Source talk to?',
               'libiio, locally or over the network to the board\'s IIO daemon', ['The ADRV9009 over USB', 'The FPGA bitstream directly', 'PuTTY'],
               'With the URI <code>ip:192.168.2.1</code>, libiio on the host reaches the IIO daemon on the board, which serves the ADRV9009 buffers.'),
             Q('Why use static IP addresses on a direct PC-to-board cable?',
               'There is no DHCP server on a point-to-point link', ['Static IPs are faster than DHCP', 'libiio only supports IPv6', 'Kuiper disables DHCP'],
               'Without a router nothing hands out addresses, so both ends need addresses in the same subnet.'),
             Q('Which file on the BOOT partition holds the FPGA bitstream?',
               '<code>BOOT.BIN</code>', ['<code>Image</code>', '<code>system.dtb</code>', '<code>uEnv.txt</code>'],
               'BOOT.BIN packs the first-stage boot loader, PMU firmware, bitstream and U-Boot. Image is the kernel; system.dtb describes the hardware to it.'),
             Q('About what continuous IQ rate (16-bit I + 16-bit Q) can Gigabit Ethernet carry?',
               'About 29 MS/s', ['About 125 MS/s', 'About 250 MS/s', 'About 1 MS/s'],
               '940 Mb/s ÷ 32 bits per complex sample ≈ 29 MS/s.'),
             Q('What is the ADRV9009\'s maximum receive bandwidth?',
               'Up to 200 MHz', ['Up to 20 MHz', 'Up to 1 GHz', 'Up to 6 GHz'],
               'That is the instantaneous bandwidth around the LO. 6 GHz is the top of the tuning range, not the bandwidth.')),
    ],
}

# ------------------------------------------------------------------ ADRV9009 digital loopback
X['adrv9009-zcu102-digital-loopback'] = {
    'insights': [
        I('6-understanding-adc-dac-internal-loopback-data-handling-jesd', 'rule', 'Throughput must balance, not bus widths',
          'Bits per clock × clock rate is what has to match. RX delivers 64 bits per clock at <i>f</i>; TX takes 128 bits per clock at <i>f</i>/2. '
          'Both are 64·<i>f</i> bits per second. Check this equality whenever you join two streaming domains. If the consumer is even slightly faster, '
          'the buffer between them eventually runs dry.'),
        I('7-modification-of-design-for-adc-dac-internal-loopback', 'pitfall', 'Tying write and read enables to 1',
          'It works here because both sides stream continuously and their clocks come from the same clock chip, so the rates are locked. '
          'If the clocks were independent, a FIFO with both enables tied high would eventually overflow or underflow. General designs gate the write '
          'with the source\'s valid signal and the read with the FIFO\'s empty or almost-empty flag.'),
        I('9-setting-up-the-hardware', 'rule', 'Where to put your test tone',
          'The receiver covers LO ± half the bandwidth: with a 2 GHz LO and 200 MHz bandwidth, 1.9–2.1 GHz. Keep the tone tens of MHz away from the LO. '
          'Right at the LO sit the DC-offset and LO-leakage corrections, and close in is where the HB3 spur appears.'),
        I('conclusion', 'industry', 'From loopback to a real product',
          'An RX → buffer → TX path with processing in the middle is a "bump-in-the-wire" platform. Insert a delay and you have the core of a radar target '
          'simulator. Add a FIR and you have a channel emulator. Add detection and modulation and you have a repeater. The JESD, clocking and data-ordering '
          'work in this tutorial is exactly what those systems need underneath.'),
    ],
    'quizzes': [
        quiz('6-understanding-adc-dac-internal-loopback-data-handling-jesd', 'Check: data rates and JESD',
             Q('RX gives 64 bits per clock at <i>f</i>. TX accepts 128 bits per clock. What TX clock gives equal throughput?',
               '<i>f</i>/2', ['2<i>f</i>', '<i>f</i>', '<i>f</i>/4'],
               '64·<i>f</i> = 128·<i>f</i><sub>TX</sub>, so <i>f</i><sub>TX</sub> = <i>f</i>/2.'),
             Q('In JESD204, what does the parameter <b>L</b> count?',
               'Serial lanes per link', ['Converters per device', 'Samples per frame', 'Frames per multiframe'],
               'M counts converters, S samples per converter per frame, and F octets per frame.'),
             Q('Why put a FIFO between the RX and TX paths?',
               'It collects samples for the wider TX word and safely crosses the clock domains', ['It removes the HB3 spur', 'It converts JESD lanes to AXI',
                                                                                                   'It adds the DMA interrupt'],
               'One block solves both problems: buffering for the 64→128-bit width change, and clock-domain crossing from the RX clock to the TX clock.')),
        quiz('end', 'Final quiz: digital loopback',
             Q('Where is the receive data tapped for the loopback?',
               '<code>packed_fifo_wr_data</code> of util_adrv9009_rx_cpack', ['The JESD RX core output', 'The AXI ADC DMA output', 'The DDR controller'],
               'After cpack the samples are packed and aligned, one complex sample per channel per clock: the natural point to fork them off.'),
             Q('The FIFO joins two 64-bit words into one 128-bit word. Where does the first-written word land?',
               'In the most significant bits, so the halves must be swapped', ['In the least significant bits', 'It alternates every word',
                                                                               'It depends on the clock ratio'],
               'TX expects the opposite order. Two slices and a concat swap the halves; skipping that produces spurs at the output.'),
             Q('Which blocks were removed from the TX side?',
               'The TX DMA and the data-offload block', ['The JESD TX core', 'util_adrv9009_tx_unpack', 'The TX transport-layer core'],
               'The loopback feeds unpack directly, so the memory-based TX source is no longer needed.'),
             Q('The LO is 2 GHz and the RX bandwidth is 200 MHz. Which input frequency can you use?',
               '2.04 GHz', ['2.5 GHz', '1.5 GHz', '200 MHz'],
               'The usable band is about 1.9–2.1 GHz. The tutorial uses 2.04 GHz.'),
             Q('An HB3 spur shows up at the output. What does the tutorial recommend?',
               'Move the input further from the LO so the FIR filter attenuates the spur', ['Raise the LO by 1 GHz', 'Swap the FIFO halves again',
                                                                                             'Lower the JESD lane rate'],
               'Low IF values put the spur where the filter\'s roll-off can\'t suppress it.')),
    ],
}

# ------------------------------------------------------------------ PetaLinux
X['adrv9009-zcu102-petalinux-build'] = {
    'insights': [
        I('5-building-the-linux-image-with-custom-hardware', 'insight', 'How the device-tree layers stack',
          '<code>pl.dtsi</code> is generated from the XSA. ADI\'s <code>pl-delete-nodes…dtsi</code> removes the generated nodes it knows are wrong, '
          'and your <code>system-user.dtsi</code> is applied last, so it wins. <code>/delete-node/</code> plus a hand-written node is the clean way to '
          'replace anything the generator got wrong, without editing generated files that are overwritten on every build.'),
        I('5-building-the-linux-image-with-custom-hardware', 'pitfall', 'KERNEL_VERSION_SANITY_SKIP hides the message, not the mismatch',
          'It\'s fine for getting a reference build through. But if the recipe\'s version and the real kernel differ, kernel modules built against '
          'the wrong headers may refuse to load later. Note the work-around in your project README so the next person knows why it is there.'),
        I('6-packaging-the-boot-binary-boot-bin', 'insight', 'The ZynqMP boot chain in one line',
          'BootROM → FSBL (sets up clocks and DDR, loads the bitstream) → PMU firmware → ARM Trusted Firmware → U-Boot → Linux. '
          'For ZynqMP, <code>petalinux-package --boot</code> adds the PMU firmware and ATF automatically, which is why the command lists only the FSBL, bitstream and U-Boot.'),
        I('7-packaging-the-sd-card-image', 'rule', 'EXT4 for development, initramfs for the field',
          'An EXT4 root filesystem on the SD card keeps every change across reboots, which is what you want while developing. An initramfs runs from RAM '
          'and comes back clean on every boot, which is what a deployed unit usually wants.'),
    ],
    'quizzes': [
        quiz('end', 'Final quiz: PetaLinux for a custom design',
             Q('Why let the first build fail on purpose?',
               'It generates <code>pl.dtsi</code> from the XSA so you can see which nodes to fix', ['It downloads the meta-adi layer',
                                                                                                    'It resets the license checksums', 'It creates BOOT.BIN'],
               'You can only delete and replace generated nodes once you know what the generator produced.'),
             Q('What do you pass to <code>petalinux-config --get-hw-description</code>?',
               'The folder that contains the .xsa', ['The .xsa file itself', 'The bitstream', 'The Vivado project file'],
               'Pointing at the file instead of its folder causes the SDT error of the newer PetaLinux flow.'),
             Q('Where do your corrected device-tree nodes go?',
               '<code>system-user.dtsi</code>', ['<code>pl.dtsi</code>', '<code>system-conf.dtsi</code>', '<code>petalinuxbsp.conf</code>'],
               'Generated files are rewritten on every build. system-user.dtsi is applied last and is yours to edit.'),
             Q('The build stops with LIC_FILES_CHKSUM does not match. What is the fix?',
               'Put the new md5 from the error into the recipe', ['Delete the LICENSE file', 'Set KERNEL_VERSION_SANITY_SKIP', 'Re-run petalinux-config'],
               'The licence text changed upstream while the recipe still holds the old checksum.'),
             Q('What does the FSBL do?',
               'Sets up the PS clocks and DDR, loads the bitstream and starts the next boot stage', ['Runs the Linux kernel', 'Mounts the root filesystem',
                                                                                                    'Programs the ADRV9009 over SPI'],
               'It is the first code from the boot medium; everything after it, including U-Boot, depends on DDR being ready.'),
             Q('Why choose an EXT4 root filesystem on the SD card?',
               'Changes persist across power cycles', ['It boots faster than initramfs', 'It\'s required by the IIO drivers', 'It makes BOOT.BIN smaller'],
               'An initramfs lives in RAM and is rebuilt on every boot.')),
    ],
}

# ------------------------------------------------------------------ XADC
X['zybo-z7-xadc-digitizing'] = {
    'insights': [
        I('5-xadc-channels', 'pitfall', 'Know the XADC input range before connecting a generator',
          'The XADC itself measures a <b>1 V</b> range: 0–1 V unipolar, or ±0.5 V bipolar. Check your board\'s analog front end: if the inputs aren\'t '
          'scaled down, anything above 1 V simply clips, and exceeding the pin\'s absolute maximum can damage the device. Set the generator\'s amplitude '
          'and offset with this in mind.'),
        I('9-sampling-rates', 'rule', 'Pick the clocks backwards from the sample rate',
          'One conversion takes 26 ADCCLK cycles, so ADCCLK = 26 × <i>f</i><sub>s</sub>. Then choose DCLK = divider × ADCCLK. For 1 MS/s: ADCCLK = 26 MHz, '
          'which is why the design runs DCLK at 104 MHz with a divider of 4.'),
        I('10-bandwidth-and-input-limitations', 'insight', 'With no anti-alias filter, everything above fs/2 folds back',
          'The Zybo\'s Pmod JA filter capacitors aren\'t fitted, so nothing stops high frequencies. At 1 MS/s a 600 kHz input appears at '
          '1000 − 600 = <b>400 kHz</b>, indistinguishable from a real 400 kHz tone. Keep test signals below 500 kHz, or fit the capacitors.'),
        I('12-hardware-design', 'industry', 'Every streaming source needs a packetiser before DMA',
          'ADCs and sensors produce endless streams, but AXI DMA thinks in packets ended by TLAST. The counter-based TLAST generator built here is the '
          'standard answer. You will meet the same block in front of every DMA in an RFSoC or SDR design, often with the length set by software as it is here.'),
    ],
    'quizzes': [
        quiz('9-sampling-rates', 'Check: XADC timing',
             Q('In continuous mode a conversion takes 26 ADCCLK cycles. What ADCCLK gives 1 MS/s?',
               '26 MHz', ['1 MHz', '104 MHz', '13 MHz'],
               '26 cycles × 1 MS/s = 26 MHz.'),
             Q('DCLK is 100 MHz and the divider is 4. What is the sample rate?',
               'About 962 kS/s', ['1 MS/s', '25 MS/s', '250 kS/s'],
               'ADCCLK = 100/4 = 25 MHz; 25 MHz ÷ 26 ≈ 961.5 kS/s. That is why the design uses 104 MHz.'),
             Q('Averaging over 16 samples is enabled. Where does the extra precision appear?',
               'In the 4 extra LSBs of the 16-bit result', ['In a separate averaging register', 'The ADC becomes 16-bit at 1 MS/s',
                                                             'Nowhere; averaging only reduces the rate'],
               'Normally those 4 LSBs are ignored for 12-bit results. With averaging they carry real information.')),
        quiz('end', 'Final quiz: XADC to MATLAB',
             Q('Why does the design need a custom IP between the XADC and AXI DMA?',
               'The DMA needs TLAST to end a transfer, and the XADC stream has none', ['The XADC outputs 12 bits but DMA needs 32',
                                                                                       'The DMA can\'t run at 104 MHz', 'The XADC has no AXI interface'],
               'The custom IP counts samples and asserts TLAST on the last one, so each button press produces one complete packet.'),
             Q('Through which PS port does the DMA write samples to DDR?',
               'S_AXI_HP0', ['M_AXI_GP0', 'EMIO', 'The UART'],
               'The high-performance slave ports give PL masters direct access to DDR. GP0 is used for control registers.'),
             Q('On the Zynq-7000, what is the GPIO number of EMIO bit 0?',
               '54', ['0', '32', '78'],
               'MIO pins use GPIO 0–53, so EMIO starts at 54. (On Zynq UltraScale+ it starts at 78.)'),
             Q('Up to what input frequency are the auxiliary channels guaranteed to reach full resolution?',
               '250 kHz', ['500 kHz', '1 MHz', '26 MHz'],
               'Even when sampled at 1 MS/s, the VAUX inputs are specified for 250 kHz of full-resolution bandwidth.'),
             Q('At 1 MS/s with no anti-alias filter, a 600 kHz input appears at…',
               '400 kHz', ['600 kHz', '1.6 MHz', '200 kHz'],
               'It folds about <i>f</i><sub>s</sub>/2: 1000 − 600 = 400 kHz.')),
    ],
}

# ------------------------------------------------------------------ HIL
X['zybo-z7-matlab-hardware-in-the-loop'] = {
    'insights': [
        I('2-environment-setup', 'insight', 'What makes it "hardware in the loop"',
          'The real hardware, here the Zybo\'s ADC and DMA chain, sits inside a loop driven by MATLAB. The same script generates the stimulus, '
          'captures the response and analyses it. A test becomes a repeatable script rather than a sequence of manual clicks, which is what lets '
          'you sweep amplitudes and frequencies, or rerun a regression after every hardware change.'),
        I('4-adding-functionality-to-our-front-end', 'pitfall', 'Release the serial port when the app closes',
          'A <code>serialport</code> object holds the COM port until it is deleted. Keep it as an app property and delete it in the figure\'s '
          '<code>CloseRequestFcn</code>; otherwise the port stays locked and the next run fails until MATLAB restarts.'),
        I('how-to-define-properties', 'rule', 'Window before the FFT',
          'Unless the capture holds an exact whole number of signal cycles, a tone spreads across neighbouring FFT bins. Multiply the samples by a window '
          '(for example <code>hann(N)</code>) before <code>fft</code>. Bin spacing is <i>f</i><sub>s</sub>/<i>N</i>: 1000 samples at 1 MS/s gives 1 kHz bins.'),
    ],
    'quizzes': [
        quiz('end', 'Final quiz: MATLAB hardware in the loop',
             Q('What replaced PuTTY for receiving samples in this version?',
               'MATLAB\'s own serial communication', ['The PicoScope SDK', 'A UDP socket', 'Vitis\'s serial terminal'],
               'Reading the serial port from MATLAB removes the copy-paste step between capture and analysis.'),
             Q('Why are some variables declared as <code>app.*</code> properties?',
               'So every callback in the app can share them', ['MATLAB requires it for numeric arrays', 'It makes them run faster',
                                                               'App Designer can\'t use local variables'],
               'Properties live as long as the app, so one button can configure the scope and another can read the data it set up.'),
             Q('What lets MATLAB set the PicoScope\'s signal generator directly?',
               'The PicoScope Support Toolbox and its instrument driver', ['The XADC Wizard', 'PuTTY logging', 'Simulink Coder'],
               'Both install from MATLAB Add-Ons; the PicoScope SDK provides the underlying driver.'),
             Q('You capture 1000 samples at 1 MS/s. What is the FFT bin spacing?',
               '1 kHz', ['1 MHz', '100 Hz', '500 kHz'],
               'Δ<i>f</i> = <i>f</i><sub>s</sub>/<i>N</i> = 1 MHz/1000 = 1 kHz.')),
    ],
}

# ------------------------------------------------------------------ Vitis Model Composer
X['vitis-model-composer-ip-core'] = {
    'insights': [
        I('5-envelope-detection', 'insight', 'Why squaring finds a pulse of unknown frequency',
          'Squaring a tone gives (<i>A</i>·cos ω<i>t</i>)² = <i>A</i>²/2 + <i>A</i>²/2·cos 2ω<i>t</i>. A low-pass filter keeps the <i>A</i>²/2 term, which '
          'depends on the pulse\'s power and not on its frequency. That is why the same detector works for any part of the chirp.'),
        I('gateway-in-out', 'insight', 'Gateway In is where doubles become hardware',
          'Simulink works in floating point; the FPGA doesn\'t. Gateway In sets the fixed-point type, meaning word length and fraction bits, that '
          'everything downstream inherits. Size it to cover the input\'s range with margin, and choose saturate rather than wrap on overflow '
          'wherever a wrapped value would look like a huge false detection.'),
        I('decimation', 'rule', 'Filter first, then downsample',
          'Before keeping one sample in <i>M</i>, the low-pass cutoff must be below <i>f</i><sub>s</sub>/(2<i>M</i>), or noise from the discarded band '
          'aliases into the band you keep. That\'s why a Digital FIR always sits in front of the Downsample block.'),
        I('final-block-diagram', 'industry', 'From a fixed threshold to CFAR',
          'Radars rarely use a fixed threshold. A <b>CFAR</b> (constant false alarm rate) detector estimates the noise level from neighbouring cells '
          'and scales the threshold with it, so false alarms stay constant as interference rises and falls. It is the natural next step for this design.'),
        I('final-result-model-composer-flow', 'pitfall', 'Re-check timing in the full design',
          'Model Composer\'s analysis times the IP on its own. In a full Vivado design, placement, routing and clocking change, so run timing again '
          'after integration before trusting the numbers.'),
    ],
    'quizzes': [
        quiz('5-envelope-detection', 'Check: envelope detection',
             Q('Why square the signal before low-pass filtering?',
               'It creates a low-frequency term proportional to power, whatever the carrier frequency',
               ['It removes the noise', 'It doubles the sample rate', 'It converts the signal to fixed point'],
               'The square has a DC term <i>A</i>²/2 plus a component at twice the frequency, which the filter removes.'),
             Q('Squaring a tone at frequency <i>f</i> produces components at…',
               'DC and 2<i>f</i>', ['<i>f</i> and 3<i>f</i>', '<i>f</i>/2 only', '<i>f</i> only'],
               'cos²θ = ½ + ½·cos 2θ.'),
             Q('What does an adaptive threshold improve over a fixed one?',
               'It keeps false alarms steady as the noise level changes', ['It uses fewer LUTs', 'It removes the need for filtering',
                                                                            'It detects pulses of a known frequency only'],
               'A fixed threshold tuned for quiet conditions fires constantly when noise rises.')),
        quiz('end', 'Final quiz: Model Composer to Vivado IP',
             Q('Which blocks mark the boundary of the hardware that becomes the IP?',
               'Gateway In and Gateway Out', ['Scope and Constant', 'The Model Composer Hub', 'FDATool'],
               'Everything between them, grouped into a subsystem, is what the Hub can generate.'),
             Q('Why build decimation from a Digital FIR plus a Downsample block?',
               'The generic Decimation block isn\'t in the AMD Toolbox, and only AMD blocks generate hardware',
               ['Simulink\'s Decimation block is too slow', 'The FIR needs a separate clock', 'Downsample adds the threshold'],
               'Generic Simulink blocks are fine for the reference model but can\'t be turned into an IP by this flow.'),
             Q('Which block makes the final pulse decision?',
               'A Relational Operator comparing with 2.5', ['The FIR filter', 'Gateway Out', 'The Downsample block'],
               'It outputs 1 when the filtered envelope exceeds the threshold, and 0 otherwise.'),
             Q('What does the Hub\'s Analyze step give you?',
               'Timing and resource reports from synthesis and implementation', ['A bitstream', 'The FIR coefficients', 'A Simulink simulation'],
               'It reports clock and timing slack and the LUT, FF, DSP and BRAM use before you commit to the IP.'),
             Q('How do you make the exported IP appear in Vivado\'s catalog?',
               'Add its folder as an IP repository in the project settings', ['Copy it into the Vivado install directory', 'Run the Hub again inside Vivado',
                                                                               'Import it as an RTL source'],
               'Once the repository is added, Ctrl+I finds the IP like any other.')),
    ],
}


def place_answers(slug, qz_list):
    for qz in qz_list:
        for q in qz['questions']:
            n = len(q['options'])
            pos = int(hashlib.md5((slug + q['q']).encode()).hexdigest(), 16) % n
            opts = q['options'][1:]
            opts.insert(pos, q['options'][0])
            q['options'], q['answer'] = opts, pos


for slug, ex in X.items():
    d = ROOT / 'content' / 'tutorials' / slug
    if not d.exists():
        raise SystemExit(f'no tutorial {slug}')
    place_answers(slug, ex['quizzes'])
    (d / 'extras.json').write_text(json.dumps(ex, indent=1, ensure_ascii=False) + '\n')
    print(slug, len(ex['insights']), 'insights,', sum(len(q['questions']) for q in ex['quizzes']), 'questions')
