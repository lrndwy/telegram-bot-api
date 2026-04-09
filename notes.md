```sudo nano /etc/snort/rules/local.rules```

```bash
# 🔹 Ping (ICMP)
alert icmp any any -> any any (
    msg:"ICMP PING DETECTED";
    sid:1000001;
    rev:2;
)

# 🔹 Nmap SYN Scan
alert tcp any any -> any any (
    flags:S;
    msg:"NMAP SYN SCAN DETECTED";
    sid:1000002;
    rev:2;
)

# 🔹 SSH (port 22)
alert tcp any any -> any 22 (
    msg:"SSH CONNECTION ATTEMPT";
    sid:1000003;
    rev:2;
)

# 🔹 HTTP (port 80)
alert tcp any any -> any 80 (
    msg:"HTTP REQUEST DETECTED";
    sid:1000004;
    rev:2;
)
```

```sudo snort -A fast -c /etc/snort/snort.conf -i eth0 -l /var/log/snort```

```nano snort-advanced-forwarder.sh```

```bash
#!/bin/bash

LOG_FILE="/var/log/snort/alert"
API_URL="http://IP_TUJUAN:3000/api/messages/send"
API_KEY="isi_api_key_anda"

tail -Fn0 $LOG_FILE | while read line
do
    if echo "$line" | grep -q "\[\*\*\]"; then
        # Ambil message
        msg=$(echo "$line" | grep -oP '\] (.*?) \[\*\*\]' | sed 's/] //; s/ \[\*\*\]//')

        # Ambil timestamp
        timestamp=$(echo "$line" | awk '{print $1}')

        # Baca baris berikutnya (IP info)
        read nextline

        proto=$(echo "$nextline" | grep -oP '\{.*?\}' | tr -d '{}')
        src_ip=$(echo "$nextline" | awk '{print $2}' | cut -d':' -f1)
        src_port=$(echo "$nextline" | awk '{print $2}' | cut -d':' -f2)
        dst_ip=$(echo "$nextline" | awk '{print $4}' | cut -d':' -f1)
        dst_port=$(echo "$nextline" | awk '{print $4}' | cut -d':' -f2)

        # Tentukan tipe serangan
        if echo "$msg" | grep -q "PING"; then type="ping"; fi
        if echo "$msg" | grep -q "NMAP"; then type="nmap"; fi
        if echo "$msg" | grep -q "SSH"; then type="ssh"; fi
        if echo "$msg" | grep -q "HTTP"; then type="http"; fi

        # Kirim ke API
        curl -s -X POST "$API_URL" \
        -H "Content-Type: application/json" \
        -H "x-api-key: $API_KEY" \
        -d "{
            \"type\": \"$type\",
            \"message\": \"$msg\",
            \"timestamp\": \"$timestamp\",
            \"protocol\": \"$proto\",
            \"source_ip\": \"$src_ip\",
            \"source_port\": \"$src_port\",
            \"destination_ip\": \"$dst_ip\",
            \"destination_port\": \"$dst_port\"
        }"
    fi
done
```

```
chmod +x snort-advanced-forwarder.sh
sudo ./snort-advanced-forwarder.sh
```
