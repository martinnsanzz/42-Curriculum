def sliding_window_maximum(nums: list[int], k: int) -> list[int]:
    if not nums or not (0 < k <= len(nums)):
        return []
    elif k == 1:
        return nums
    
    maximum_nums = []

    for i in range(len(nums)):
        if i + k > len(nums):
            break
        window = nums[i: i + k]
        maximum_nums.append(max(window))
    return maximum_nums

if __name__ == "__main__":
    nums = [1, 2 , 3]
    k = 0

    print(sliding_window_maximum(nums, k))