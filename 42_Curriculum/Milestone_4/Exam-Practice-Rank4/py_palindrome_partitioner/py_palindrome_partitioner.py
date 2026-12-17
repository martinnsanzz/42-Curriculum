def is_palindrome(text: str) -> bool:
    print(text)
    return text == text[::-1]

def palindrome_partitioner(s: str) -> int:
    n = len(s)
    if n <= 1:
        return 0

    # pieces[i] = fewest palindromes needed for the first i characters
    pieces = [0] + [n] * n

    for end in range(1, n + 1):
        for start in range(end):
            if is_palindrome(s[start:end]):
                pieces[end] = min(pieces[end], pieces[start] + 1)

    return pieces[n] - 1

if __name__ == "__main__":
    s = "Hello"
    print(palindrome_partitioner(s))