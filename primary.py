import socket
import random
import pickle

def dot_product_mod2(s1, s2):
    res = 0
    for i in range(len(s1)):
        res ^= (int(s1[i]) & int(s2[i]))
    return res

def generate_database(m=128):
    U = ["".join(random.choice("01") for _ in range(m)) for _ in range(10)]
    with open("primary.txt", "w") as f:
        for u in U:
            f.write(u + "\n")    

def run_primary():
    m = 10**5
    t = 20
    seed_size = 32
    bits_sent = 0
    bits_received = 0   
    
    # generate_database(m)
    try:
        with open("primary.txt", "r") as f:
            U = [line.strip() for line in f.readlines()]
    except FileNotFoundError:
        print("Error: primary.txt not found.")
        return

    print(f"[Primary] Database U loaded ({len(U)} strings, length {m} each)")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('localhost', 65432))
        s.listen()
        print("[Primary] Waiting for connection...")
        conn, addr = s.accept()
        
        seed = random.randint(0, 2**seed_size - 1)
        conn.sendall(pickle.dumps((seed, t)))
        bits_sent += (seed_size + 8)
        random.seed(seed)
        
        R = ["".join(random.choice("01") for _ in range(m)) for _ in range(t)]
        
        all_fingerprints = []
        for u in U:
            all_fingerprints.append([dot_product_mod2(u, r) for r in R])
        
        conn.sendall(pickle.dumps(all_fingerprints))
        bits_sent += (len(U) * t)
        print(f"[Primary] Sent fingerprints for all {len(U)} strings")
        for i, fingerprints in enumerate(all_fingerprints):
            print(f"[Primary] Fingerprint for string {i}: {''.join(map(str, fingerprints))}")

        data = conn.recv(1024)
        requested_idx = pickle.loads(data)
        bits_received += 4
        
        if requested_idx != -1:
            print(f"[Primary] Sending full string for index {requested_idx}")
            conn.sendall(pickle.dumps(U[requested_idx]))
            bits_sent += m
            
    print(f"\n[Primary] Total bits sent: {bits_sent}")
    print(f"[Primary] Total bits received: {bits_received}")
    print(f"[Primary] Total communication: {bits_sent + bits_received} bits")

if __name__ == "__main__":
    run_primary()