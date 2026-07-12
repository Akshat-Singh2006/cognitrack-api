# SuperMemo-2 algorithm implementation... this is the core logic to know which card to review first
def calculate_sm2(score: int, n: int, current_interval: int, current_ease: float):
    # successful recall (score >= 3)
    if score >= 3: 
        if n == 0:
            new_interval = 1
        elif n == 1:
            new_interval = 6
        else: 
            new_interval = round(current_interval * current_ease)
        new_n = n + 1
    
    # unsuccessful recall (score < 3)
    else:
        new_n = 0
        new_interval = 1
    
    # calculate new ease factor with the complex formula given below (also default ease factor is 2.5)
    new_ease = current_ease + (0.1 - (5 - score) * (0.08 + (5 - score) * 0.02))

    # acc to set rules, we dont want to repeat the card too much so we set the lower limit on ease as 1.3
    if new_ease < 1.3:
        new_ease = 1.3

    # return the tuple for the next review date..and calculation when that date comes
    return new_n, new_interval, round(new_ease, 3) 