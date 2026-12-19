#ifndef CONTAINERS_H
#define CONTAINERS_H

#include <cstddef>

struct ContainerError {
    const char* message;
    explicit ContainerError(const char* m) : message(m) {}
};

template <typename T>
class DynamicArray {
private:
    T* data_;
    std::size_t size_;
    std::size_t capacity_;

    void reserve(std::size_t new_capacity) {
        T* new_data = new T[new_capacity];
        for (std::size_t i = 0; i < size_; ++i) new_data[i] = data_[i];
        delete[] data_;
        data_ = new_data;
        capacity_ = new_capacity;
    }

public:
    DynamicArray() : data_(nullptr), size_(0), capacity_(0) {}

    explicit DynamicArray(std::size_t count, const T& value = T())
        : data_(nullptr), size_(count), capacity_(count) {
        if (count > 0) {
            data_ = new T[count];
            for (std::size_t i = 0; i < count; ++i) data_[i] = value;
        }
    }

    DynamicArray(const DynamicArray& other)
        : data_(nullptr), size_(other.size_), capacity_(other.size_) {
        if (size_ > 0) {
            data_ = new T[size_];
            for (std::size_t i = 0; i < size_; ++i) data_[i] = other.data_[i];
        }
    }

    DynamicArray& operator=(const DynamicArray& other) {
        if (this != &other) {
            T* new_data = nullptr;
            if (other.size_ > 0) {
                new_data = new T[other.size_];
                for (std::size_t i = 0; i < other.size_; ++i) new_data[i] = other.data_[i];
            }
            delete[] data_;
            data_ = new_data;
            size_ = other.size_;
            capacity_ = other.size_;
        }
        return *this;
    }

    ~DynamicArray() { delete[] data_; }

    bool empty() const { return size_ == 0; }
    std::size_t size() const { return size_; }

    void push_back(const T& value) {
        T copy(value);
        if (size_ == capacity_) reserve(capacity_ == 0 ? 4 : capacity_ * 2);
        data_[size_++] = copy;
    }

    T pop_back() {
        if (size_ == 0) throw ContainerError("Array is empty");
        return data_[--size_];
    }

    T& front() {
        if (size_ == 0) throw ContainerError("Array is empty");
        return data_[0];
    }

    const T& front() const {
        if (size_ == 0) throw ContainerError("Array is empty");
        return data_[0];
    }

    T& back() {
        if (size_ == 0) throw ContainerError("Array is empty");
        return data_[size_ - 1];
    }

    const T& back() const {
        if (size_ == 0) throw ContainerError("Array is empty");
        return data_[size_ - 1];
    }

    T& operator[](std::size_t index) {
        if (index >= size_) throw ContainerError("Index out of range");
        return data_[index];
    }

    const T& operator[](std::size_t index) const {
        if (index >= size_) throw ContainerError("Index out of range");
        return data_[index];
    }

    void clear() { size_ = 0; }

    void swap(DynamicArray& other) {
        T* d = data_;
        data_ = other.data_;
        other.data_ = d;
        std::size_t s = size_;
        size_ = other.size_;
        other.size_ = s;
        std::size_t c = capacity_;
        capacity_ = other.capacity_;
        other.capacity_ = c;
    }
};

template <typename T>
class Stack {
private:
    DynamicArray<T> items_;

public:
    void push(const T& value) { items_.push_back(value); }
    T pop() { return items_.pop_back(); }
    T& top() { return items_.back(); }
    const T& top() const { return items_.back(); }
    bool empty() const { return items_.empty(); }
    std::size_t size() const { return items_.size(); }
};

template <typename T>
class Queue {
private:
    struct Node {
        T value;
        Node* next;
        explicit Node(const T& v) : value(v), next(nullptr) {}
    };

    Node* head_;
    Node* tail_;
    std::size_t size_;

    Queue(const Queue&);
    Queue& operator=(const Queue&);

public:
    Queue() : head_(nullptr), tail_(nullptr), size_(0) {}

    ~Queue() {
        while (head_) {
            Node* next = head_->next;
            delete head_;
            head_ = next;
        }
    }

    bool empty() const { return size_ == 0; }
    std::size_t size() const { return size_; }

    void push(const T& value) {
        Node* node = new Node(value);
        if (tail_) tail_->next = node;
        else head_ = node;
        tail_ = node;
        ++size_;
    }

    T pop() {
        if (!head_) throw ContainerError("Queue is empty");
        Node* node = head_;
        T value = node->value;
        head_ = node->next;
        if (!head_) tail_ = nullptr;
        delete node;
        --size_;
        return value;
    }

    T& front() {
        if (!head_) throw ContainerError("Queue is empty");
        return head_->value;
    }
};

#endif
