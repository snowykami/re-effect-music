"""导出与硬件探测使用完全相同的编码参数。"""


def options(encoder, width, fps, lossless=False, height=None, hdr=None):
    if lossless:
        return "libx264rgb -preset veryfast -qp 0 -pix_fmt rgb24"
    uhd = width >= 3840
    qhd = not uhd and (height == 1440 if height is not None else width >= 2560)
    ten_bit = uhd or bool(hdr)
    codec = "hevc" if ten_bit else "h264"
    if encoder == "cpu":
        if not ten_bit and not qhd:
            return "libx264 -preset veryfast -crf 15 -pix_fmt yuv420p"
        if ten_bit:
            trc_x265 = ("arib-std-b67" if hdr == "hlg" else "smpte2084") if hdr else "bt709"
            prim_x265 = "bt2020" if hdr else "bt709"
            mat_x265 = "bt2020nc" if hdr else "bt709"
            extra_x265 = f":hdr-opt=1:repeat-headers=1:colorprim={prim_x265}:transfer={trc_x265}:colormatrix={mat_x265}" + (":max-cll=1000,200" if hdr == "pq" else "")
            preset = "slow" if uhd else "fast"
            config = f"libx265 -preset {preset} -crf 16 -x265-params aq-mode=3{extra_x265}"
        else:
            config = "libx264 -preset medium"
    elif encoder == "nvenc":
        config = (f"{codec}_nvenc -preset p6 -tune hq -rc vbr -multipass qres"
                  " -rc-lookahead 24 -bf 3 -spatial-aq 1 -aq-strength 8")
    else:
        config = f"{codec}_videotoolbox -prio_speed 0"
    if uhd:
        rate, peak, buf = (150, 210, 300)
    elif qhd:
        rate, peak, buf = (55, 72, 110) if width > 2560 else (50, 65, 100)
    else:
        rate, peak, buf = (35, 48, 70) if (width > 1920 or hdr) else (30, 40, 60)
    if not (ten_bit and encoder == "cpu"):
        config += f" -b:v {rate}M"
    config += f" -maxrate {peak}M -bufsize {buf}M -g {2*fps}"
    if ten_bit:
        config += " -tag:v hvc1 -profile:v main10 -pix_fmt " + ("yuv420p10le" if encoder == "cpu" else "p010le")
    else:
        config += " -pix_fmt yuv420p"
    if hdr:
        trc = "arib-std-b67" if hdr == "hlg" else "smpte2084"
        return (config + f" -vf scale=out_color_matrix=bt2020,setparams=colorspace=bt2020nc:color_primaries=bt2020:color_trc={trc}"
                f" -colorspace bt2020nc -color_primaries bt2020 -color_trc {trc}")
    return (config + " -vf scale=out_color_matrix=bt709,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709"
            " -colorspace bt709 -color_primaries bt709 -color_trc bt709")
