import sys
import heapq
from collections import defaultdict

class Uzel:
    def __init__(self, chastota, simvol=None, levo=None, pravo=None):
        self.chastota = chastota
        self.simvol = simvol
        self.levo = levo
        self.pravo = pravo

    def __lt__(self, drugoy):
        return self.chastota < drugoy.chastota

def podschitat_chastotu(filename):
    chastota = defaultdict(int)
    with open(filename, 'rb') as f:
        while True:
            bayt = f.read(1)
            if not bayt:
                break
            chastota[bayt] += 1
    return chastota

def postroit_derevo(chastota):
    ochered = []
    for simvol, ch in chastota.items():
        heapq.heappush(ochered, Uzel(ch, simvol))

    while len(ochered) > 1:
        levyy = heapq.heappop(ochered)
        pravyy = heapq.heappop(ochered)
        sovmeshchennyy = Uzel(levyy.chastota + pravyy.chastota, None, levyy, pravyy)
        heapq.heappush(ochered, sovmeshchennyy)

    return heapq.heappop(ochered) if ochered else None

def sozdat_kody(uzel, tekushchiy_kod="", kody=None):
    if kody is None:
        kody = {}
    if uzel.simvol is not None:
        kody[uzel.simvol] = tekushchiy_kod if tekushchiy_kod else "0"
        return kody
    sozdat_kody(uzel.levo, tekushchiy_kod + "0", kody)
    sozdat_kody(uzel.pravo, tekushchiy_kod + "1", kody)
    return kody

def serializovat_derevo(uzel, f):
    if uzel.simvol is not None:
        f.write(b'\x01')
        f.write(uzel.simvol)
    else:
        f.write(b'\x00')
        serializovat_derevo(uzel.levo, f)
        serializovat_derevo(uzel.pravo, f)

def deserializovat_derevo(f):
    flag = f.read(1)
    if not flag:
        return None
    if flag[0] == 1:
        simvol = f.read(1)
        if not simvol:
            raise ValueError("error")
        return Uzel(0, simvol)
    else:
        levo = deserializovat_derevo(f)
        pravo = deserializovat_derevo(f)
        if levo is None or pravo is None:
            raise ValueError("error derevo")
        return Uzel(0, None, levo, pravo)

def kodirovat_fail(vhodnoy_fail, vyhodnoy_fail):
    chastota = podschitat_chastotu(vhodnoy_fail)
    if not chastota:
        open(vyhodnoy_fail, 'wb').close()
        return

    koren = postroit_derevo(chastota)
    kody = sozdat_kody(koren)

    with open(vyhodnoy_fail, 'wb') as f:
        serializovat_derevo(koren, f)

        bitovaya_stroka = []
        with open(vhodnoy_fail, 'rb') as vf:
            while True:
                bayt = vf.read(1)
                if not bayt:
                    break
                bitovaya_stroka.append(kody[bayt])

        polnaya_stroka = ''.join(bitovaya_stroka)

        dopolneniye = (8 - len(polnaya_stroka) % 8) % 8
        polnaya_stroka += '0' * dopolneniye

        f.write(bytes([dopolneniye]))

        for i in range(0, len(polnaya_stroka), 8):
            bayt_str = polnaya_stroka[i:i+8]
            f.write(bytes([int(bayt_str, 2)]))

def dekodirovat_fail(vhodnoy_fail, vyhodnoy_fail):
    with open(vhodnoy_fail, 'rb') as f:
        pervyy_bayt = f.read(1)
        if not pervyy_bayt:
            open(vyhodnoy_fail, 'wb').close()
            return
        f.seek(0)

        try:
            koren = deserializovat_derevo(f)
        except (ValueError, OSError):
            raise ValueError("error file damage")

        if koren is None:
            open(vyhodnoy_fail, 'wb').close()
            return

        dopolneniye_bayt = f.read(1)
        if not dopolneniye_bayt:
            open(vyhodnoy_fail, 'wb').close()
            return
        dopolneniye = dopolneniye_bayt[0]

        zakodirovannye_bayty = f.read()
        if not zakodirovannye_bayty and dopolneniye == 0:
            open(vyhodnoy_fail, 'wb').close()
            return

        bitovaya_stroka = ''.join(f"{bayt:08b}" for bayt in zakodirovannye_bayty)
        if dopolneniye > 0:
            bitovaya_stroka = bitovaya_stroka[:-dopolneniye]

        tekushchiy = koren
        with open(vyhodnoy_fail, 'wb') as vf:
            for bit in bitovaya_stroka:
                if bit == '0':
                    tekushchiy = tekushchiy.levo
                else:
                    tekushchiy = tekushchiy.pravo

                if tekushchiy.simvol is not None:
                    vf.write(tekushchiy.simvol)
                    tekushchiy = koren

def main():
    if len(sys.argv) != 4:
        print("Использование:")
        print("  python huffman.py -e <вход.txt> <выход.huf>  (кодирование)")
        print("  python huffman.py -d <вход.huf> <выход.txt>  (декодирование)")
        sys.exit(1)

    rezhim, vhod, vyhod = sys.argv[1], sys.argv[2], sys.argv[3]

    if rezhim == "-e":
        kodirovat_fail(vhod, vyhod)
        print("Кодирование завершено.")
    elif rezhim == "-d":
        try:
            dekodirovat_fail(vhod, vyhod)
            print("Декодирование завершено.")
        except Exception as e:
            print(f"Ошибка при декодировании: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print("Неизвестный режим:", rezhim)
        sys.exit(1)

if __name__ == "__main__":
    main()