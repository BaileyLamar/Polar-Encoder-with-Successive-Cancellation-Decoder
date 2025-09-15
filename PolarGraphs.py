from random import gauss, randint
import math
import matplotlib.pyplot as plt
from math import log10


def normal_round(n):
    if n - math.floor(n) < 0.5:
        return math.floor(n)
    return math.ceil(n)


def log_2(a: int):
    base: int = 2
    exp: int = 1
    while pow(base, exp) != a:
        exp += 1
    return exp


def XOR(bit_1: int, bit_2: int) -> int:
    return (bit_1 + bit_2) % 2


def add_freeze_bits(data: list[int], rel_seq: list[int], num_frozen_bits: list[int]) -> list[int]:
    for index in rel_seq[0: num_frozen_bits]:
        data.insert(index, 0)
    return data


def freeze_bits(data: list[int], rel_seq: list[int], num_frozen_bits: int) -> list[int]:
    for index in rel_seq[0: num_frozen_bits]:
        data[index] = 0
    return data


def encode(data: list[int]) -> str:
    for xor_i in range(log_2(len(data))):
        xor_pattern_num: int = pow(2, xor_i)
        xor_cooldown: int = 0
        for i in range(len(data)):
            if xor_cooldown < xor_pattern_num and xor_cooldown >= 0:
                data[i] = XOR(data[i], data[i + xor_pattern_num])
            elif xor_cooldown >= xor_pattern_num:
                xor_cooldown = -xor_pattern_num
            xor_cooldown += 1
    return data


def modulate(data: list[str]) -> list[str]:
    new_data: list[int] = []
    for bit in data:
        if bit == 0:
            new_data.append(1)
        elif bit == 1:
            new_data.append(-1)
    return new_data


def gaussian_noise(modulated_data: list[int], SNR: int) -> list[float]:
    noised_bits: list[float] = []
    sigma: float = pow(10, -SNR / 20)
    for bit in modulated_data:
        noised_bits.append(bit + gauss(0, sigma))
    return noised_bits


def upper_math(Lp: float, Lq: float) -> float:
    if Lp > 0:
        sign_Lp: int = 1
    else:
        sign_Lp: int = -1
    if Lq > 0:
        sign_Lq: int = 1
    else:
        sign_Lq: int = -1
    return sign_Lp * sign_Lq * min(abs(Lp), abs(Lq))


def lower_math(Lp: float, Lq: float, bit: int) -> float:
    return Lq + (1 - 2 * bit) * Lp


def hard_decide(llr):
    if llr > 0:
        return 0
    else:
        return 1


def decode(llrs, bits, xord_bits, num_frozen_bits, rel_seq):
    if len(llrs) == 2:
        upper_llr = upper_math(llrs[0], llrs[1])
        upper_bit = hard_decide(upper_llr)
        bits_length: int = len(bits)
        if bits_length in rel_seq[:num_frozen_bits]:
            upper_bit = 0
        bits.append(upper_bit)
        lower_llr = lower_math(llrs[0], llrs[1], upper_bit)
        lower_bit = hard_decide(lower_llr)
        if (bits_length + 1) in rel_seq[:num_frozen_bits]:
            bits.append(0)
        else:
            bits.append(lower_bit)

        xord_bits.append(XOR(upper_bit, lower_bit))
        xord_bits.append(lower_bit)
        return bits, xord_bits

    else:
        upper_half = llrs[0: len(llrs) // 2]
        lower_half = llrs[len(llrs) // 2: len(llrs) + 1]

        
        upper_llrs = [upper_math(upper_half[i], lower_half[i]) for i in range(len(upper_half))]
        bits, xord_bits = decode(upper_llrs, bits, xord_bits, num_frozen_bits, rel_seq)
        
        lower_llrs = [lower_math(upper_half[i], lower_half[i], xord_bits[-len(lower_half):][i]) for i in range(len(lower_half))]
        bits, xord_bits = decode(lower_llrs, bits, xord_bits, num_frozen_bits, rel_seq)
        
        
        xor_pattern_num = len(upper_llrs)
        xor_cooldown: int = 0
        for i in range(len(xord_bits)):
            if xor_cooldown < xor_pattern_num and xor_cooldown >= 0:
                xord_bits[i] = XOR(xord_bits[i], xord_bits[i + xor_pattern_num])
            elif xor_cooldown >= xor_pattern_num:
                xor_cooldown = -xor_pattern_num
            xor_cooldown += 1
        return bits, xord_bits 


def break_up_str(string: str, length: int) -> list[str]:
    bits_str_list = []
    for i in range(length, len(string) + length, length):
        bits_str_list.append(string[i - length: i])
    return bits_str_list


def reconstruct_message(bits, reliability_sequence, num_frozen_bits):
    reconstructed_bits: list[int] = []
    for i, bit in enumerate(bits):
        if i not in reliability_sequence[0: num_frozen_bits]:
            reconstructed_bits.append(bit)
    reconstructed_bits.reverse()
    return reconstructed_bits


def find_reliability_sequence(block_size: int):
    # Uses binary to represent polynomials
    reliability_values: list[int] = []
    reliability_sequence: list[int] = [0, 1]
    beta = pow(2, 1/4)
    for i in range(block_size):
        binary_rep: str = bin(i)[2:]
        poly_sum: float = pow(beta, len(binary_rep))
        for bit_i, bit in enumerate(binary_rep[::-1]):
            print(bit)
            if bit == 1:
                poly_sum += pow(beta, bit_i)
        reliability_values.append(poly_sum)
    print(reliability_values)
        


def main():
    find_reliability_sequence(8)
    xs = []
    ys = []
    for SNR in range(1, 11):
        reliability_sequence: list[int] = [0, 1, 2, 4, 3, 5, 6, 7]
        rate: list[int] = [4, 8]
        num_frozen_bits: int = rate[1] - rate[0]
        message = ""
        for _ in range(150000):
            message += str(randint(0, 1))
        pieces = break_up_str(message, 4)
        reconstructed_message = ""
        for piece in pieces:
            data = [int(bit) for bit in list(piece)]
            data.reverse()
            data = add_freeze_bits(data, reliability_sequence, num_frozen_bits)
            data = encode(data)
            data = modulate(data)
            data = gaussian_noise(data, SNR)
            bits, _ = decode(data, [], [], num_frozen_bits, reliability_sequence)
            reconstructed_bits: list[int] = []
            for i, bit in enumerate(bits):
                if i not in reliability_sequence[0: num_frozen_bits]:
                    reconstructed_bits.append(bit)
            reconstructed_bits.reverse()
            for bit in reconstructed_bits:
                reconstructed_message += str(bit)
        errors = 0
        for i in range(len(message)):
            if message[i] != reconstructed_message[i]:
                errors += 1
        xs.append(SNR)
        ys.append(log10(errors / len(message) + 0.0000001))
    fig, axes = plt.subplots()
    # fig.set_facecolor("black")
    # axes.set_facecolor("black")
    axes.plot(xs, ys)
    axes.set_xlabel("SNR")
    axes.set_ylabel("BER")
    plt.show()


if __name__ =="__main__":
    main()
