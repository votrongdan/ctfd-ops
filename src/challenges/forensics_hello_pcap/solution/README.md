# Packet Inspector 101 - Solution Writeup

## Analysis
The challenge provides a packet capture file `evidence.pcap`.

## Solution Steps
1. **Using Wireshark**:
   - Open `evidence.pcap` in Wireshark.
   - Apply display filter `http`.
   - Right-click the HTTP POST packet to `/api/v1/authenticate` and select **Follow -> TCP Stream**.
   - Read the payload containing: `{"username":"admin","secret_flag":"flag{...}"}`.

2. **Using strings / grep**:
   ```bash
   strings evidence.pcap | grep flag
   ```

3. **Automated Python**:
   From the challenge directory run `python3 solution/solve.py INSTANCE_URL` with the website link shown by Whale. The script reads the JSON field from the synthetic capture. Submit the recovered value in CTFd while the instance is active.
