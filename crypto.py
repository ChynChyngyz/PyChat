import math
import random

def binWord(word):
    master = ""
    for letter in word:
        temp = bin(ord(letter))[2:]
        while len(temp) < 7:
            temp = '0' + temp
        master = master + temp
    return master

def xcrypt(message, key):
    count = 0
    master = ""
    for letter in message:
        if count == len(key):
            count = 0
        master += str(int(letter) ^ int(key[count]))
        count += 1
    return master

def x_encode(string, number):
    return xcrypt(binWord(string), bin(number)[2:])

def refract(binary):
    master = ""
    for x in range(0, int(len(binary) / 7)):
        master += chr(int(binary[x * 7: (x + 1) * 7], 2) + 0)
    return master

def formatNumber(number):
    temp = str(number)
    while len(temp) < 4:
        temp = '0' + temp
    return temp

def isPrime(number):
    x = 1
    if number == 2 or number == 3:
        return True
    while x < math.sqrt(number):
        x += 1
        if number % x == 0:
            return False
    return True

def generate_prime():
    prime = random.randint(1000, 9000)
    while not isPrime(prime):
        prime = random.randint(1000, 9000)
    return prime