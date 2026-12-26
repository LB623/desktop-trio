"""Mark SKRenderer samples as premultiplied on FFmpeg versions with alpha metadata."""
import subprocess

# FFmpeg 8.1 can infer straight alpha for both raw BGRA and FFV1 despite
# overlay=alpha=premultiplied. Older builds use the overlay option alone.
help_text=subprocess.check_output(['ffmpeg','-hide_banner','-h','filter=setparams'],stderr=subprocess.STDOUT)
premultiplied='setparams=alpha_mode=premultiplied,' if b'alpha_mode' in help_text else ''

if __name__=='__main__':
    print(premultiplied)
