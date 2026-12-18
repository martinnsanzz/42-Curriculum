
def array_rotation_detector(arr1: list, arr2: list) -> bool:
    if len(arr1) != len(arr2):
        return False

    doubled = arr1 + arr1
    n = len(arr1)

    for i in range(n):
        if doubled[i:i + n] == arr2:
            return True

    return n == 0

if __name__ == "__main__":
    arr1 = [1, 2, 3, 4, 5]
    arr2 = [5, 1, 2, 3, 4]

    print(array_rotation_detector(arr1, arr2))