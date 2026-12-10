zonescount = 0

with open ("sample_client.txt", encoding = "utf-8", errors="replace") as client:
    for line in client:
        line = line.strip()
        if("Set Source" in line):
            if("(null)" in line or "(unknown)" in line):
                continue
            date, time, rline = line.split(" ", 2)
            timestamp = f"{date} {time}"
            zonename = rline.split("[SCENE] Set Source [")[1].rstrip("]")
            zonescount += 1
            print(f"{timestamp} {zonename}")
print(f"Total Amount of Zones: {zonescount}")