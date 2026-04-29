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
    with open("secondary.txt", "w") as f:
        for u in U:
            f.write(u + "\n")

def recv_all(sock):
    data = b""
    while True:
        part = sock.recv(4096)
        data += part
        if len(part) < 4096:
            break
    return data

def run_secondary():
    m = 10**5
    bits_sent = 0
    bits_received = 0

    # generate_database(m)
    try:
        with open("secondary.txt", "r") as f:
            V = [line.strip() for line in f.readlines()]
        print(f"[Secondary] Database V loaded ({len(V)} strings, length {m} each)")
    except FileNotFoundError:
        print("Error: secondary.txt not found.")
        return

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect(('localhost', 65432))
        
        raw_header = s.recv(1024)
        seed, t = pickle.loads(raw_header)
        bits_received += (32 + 8)
        random.seed(seed)
        R = ["".join(random.choice("01") for _ in range(m)) for _ in range(t)]
        
        alice_fps = pickle.loads(recv_all(s))
        bits_received += (len(alice_fps) * t)

        match_found = False
        verification_used = False
        possible_collision_unresolved = False

        print(f"[Secondary] Computed fingerprints: ")
        for k in range(10):
            bob_fp = [dot_product_mod2(V[k], r) for r in R]
            print(f"[Secondary] Fingerprint for string {k}: {''.join(map(str, bob_fp))}")
            # manually creating collision for testing
            # if k==3:
            #    bob_fp = alice_fps[k]

            if bob_fp == alice_fps[k]:
                if not verification_used:
                    print(f"[Secondary] Fingerprint match at index {k}. Requesting full string to verify...")
                    s.sendall(pickle.dumps(k)) 
                    bits_sent += 4

                    full_u = pickle.loads(recv_all(s))
                    bits_received += m
                    verification_used = True
                    
                    if full_u == V[k]:
                        print(f"[Secondary] SUCCESS: Verified match at index {k}")
                        match_found = True
                        break
                    else:
                        print(f"[Secondary] Index {k} was a false positive. Continuing search...")
                else:
                    print(f"[Secondary] Another match at index {k}, but budget exhausted.")
                    possible_collision_unresolved = True
                    break 

        if match_found:
            print("[Secondary] FINAL OUTPUT: YES")
        elif possible_collision_unresolved:
            print("[Secondary] FINAL OUTPUT: ?")
        else:
            if not verification_used:
                print("[Secondary] No fingerprints matched.")
                s.sendall(pickle.dumps(-1))
                bits_sent += 4
            print("[Secondary] FINAL OUTPUT: NO")
    
    print(f"[Secondary] Total bits sent: {bits_sent}")
    print(f"[Secondary] Total bits received: {bits_received}")
    print(f"[Secondary] Total communication: {bits_sent + bits_received} bits")

if __name__ == "__main__":
    run_secondary()