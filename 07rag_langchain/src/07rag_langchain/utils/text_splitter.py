
from langchain_text_splitters import RecursiveCharacterTextSplitter


SAMPLE_TEXT = '''
# Introduction to Machine Learning

Machine learning is a subset of artificial intelligence that enables systems to
learn patterns from data and improve at a task without being explicitly
programmed for every case.

## Types of Machine Learning

The field is usually divided into three broad categories, based on the kind of
feedback the system learns from.

### Supervised Learning

In supervised learning the model is trained on labeled examples, where each
input is paired with the correct output. The goal is to learn a mapping that
generalizes to unseen data. Common tasks are classification (predicting a
category) and regression (predicting a number).

### Unsupervised Learning

Unsupervised learning works with unlabeled data and tries to discover structure
on its own, such as grouping similar points together (clustering) or reducing
the number of features while keeping the important information.

### Reinforcement Learning

Reinforcement learning trains an agent to make a sequence of decisions by
rewarding good actions and penalizing bad ones. Over time the agent learns a
policy that maximizes its total reward.
'''

SAMPLE_CODE = """
def quicksort(items):
    \"\"\"Sort a list using the quicksort algorithm and return a new list.\"\"\"
    if len(items) <= 1:
        return items
    pivot = items[len(items) // 2]
    left = [x for x in items if x < pivot]
    middle = [x for x in items if x == pivot]
    right = [x for x in items if x > pivot]
    return quicksort(left) + middle + quicksort(right)


def binary_search(sorted_items, target):
    \"\"\"Return the index of target in a sorted list, or -1 if not found.\"\"\"
    low, high = 0, len(sorted_items) - 1
    while low <= high:
        mid = (low + high) // 2
        if sorted_items[mid] == target:
            return mid
        if sorted_items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1


if __name__ == "__main__":
    data = [9, 3, 7, 1, 8, 2, 5]
    ordered = quicksort(data)
    print("sorted:", ordered)
    print("index of 7:", binary_search(ordered, 7))
"""



def recursive_splitter():
    splitter = RecursiveCharacterTextSplitter(
        chunk_size = 500 ,
        chunk_overlap = 50 , 
        separators=["\n\n", "\n" , " ", ""]
    )

    chunks = splitter.split_text(SAMPLE_TEXT)

    print(f'original characters {len(SAMPLE_TEXT)}')
    print(f"Number of chunks {len(chunks)}")
    print(f"chunk sizes : {[len(c) for c in chunks]}")
    print(f"\nfirst chunk preview : \n {chunks[0][:200]}...")


def overlap_importance():
    text = 'the quick brown fix jumps over the lazy dog' * 10 

    # without overlap 
    no_overlap = RecursiveCharacterTextSplitter(
        chunk_size = 50 ,
        chunk_overlap= 0 
    )

    # overlap 
    no_overlap = RecursiveCharacterTextSplitter(
        chunk_size = 50 ,
        chunk_overlap= 20 
    )
if __name__ == '__main__':
    recursive_splitter()

