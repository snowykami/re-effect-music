"""导出与硬件探测使用完全相同的编码参数。"""


def options(encoder, width, fps, lossless=False):
    if lossless:
        return "libx264rgb -preset veryfast -qp 0 -pix_fmt rgb24 -vf vflip"
    uhd = width == 3840
    codec = "hevc" if uhd else "h264"
    if encoder == "cpu":
        if width == 1920:
            return "libx264 -preset veryfast -crf 15 -pix_fmt yuv420p -vf vflip"
        config = ("libx265 -preset slow -crf 16 -x265-params aq-mode=3"
                  if uhd else "libx264 -preset medium")
    elif encoder == "nvenc":
        config = (f"{codec}_nvenc -preset p6 -tune hq -rc vbr -multipass qres"
                  " -rc-lookahead 24 -bf 3 -spatial-aq 1 -aq-strength 8")
    else:
        config = f"{codec}_videotoolbox -prio_speed 0"
    rate, peak, buf = {1920:(30,40,60), 2560:(50,65,100), 3840:(150,210,300)}[width]
    if not (uhd and encoder == "cpu"):
        config += f" -b:v {rate}M"
    config += f" -maxrate {peak}M -bufsize {buf}M -g {2*fps}"
    if uhd:
        config += " -tag:v hvc1 -profile:v main10 -pix_fmt " + ("yuv420p10le" if encoder == "cpu" else "p010le")
    else:
        config += " -pix_fmt yuv420p"
    return (config + " -vf vflip,scale=out_color_matrix=bt709"
            " -colorspace bt709 -color_primaries bt709 -color_trc bt709")
