def my_decorator(func):
    def wrapper():
        print("***")
        func()

    return wrapper

@my_decorator
def my_func():
    print("hello")

my_func()