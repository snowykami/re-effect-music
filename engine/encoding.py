"""导出与硬件探测使用完全相同的编码参数。"""


def options(encoder, width, fps, lossless=False, height=None):
    if lossless:
        return "libx264rgb -preset veryfast -qp 0 -pix_fmt rgb24"
    uhd = width >= 3840
    qhd = not uhd and (height == 1440 if height is not None else width >= 2560)
    codec = "hevc" if uhd else "h264"
    if encoder == "cpu":
        if not uhd and not qhd:
            return "libx264 -preset veryfast -crf 15 -pix_fmt yuv420p"
        config = ("libx265 -preset slow -crf 16 -x265-params aq-mode=3"
                  if uhd else "libx264 -preset medium")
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
        rate, peak, buf = (35, 48, 70) if width > 1920 else (30, 40, 60)
    if not (uhd and encoder == "cpu"):
        config += f" -b:v {rate}M"
    config += f" -maxrate {peak}M -bufsize {buf}M -g {2*fps}"
    if uhd:
        config += " -tag:v hvc1 -profile:v main10 -pix_fmt " + ("yuv420p10le" if encoder == "cpu" else "p010le")
    else:
        config += " -pix_fmt yuv420p"
    return (config + " -vf scale=out_color_matrix=bt709"
            " -colorspace bt709 -color_primaries bt709 -color_trc bt709")
