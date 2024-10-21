import tkinter
import tkinter as tk
from tkinter import *
from tkinter import ttk
from tkinter.messagebox import showwarning
from tkinter.ttk import Progressbar
import sqlite3
import sqlite3 as sql

# удаление выделенного элемента
def delete():
    selection = languages_listbox.curselection()
    # мы можем получить удаляемый элемент по индексу
    # selected_language = languages_listbox.get(selection[0])
    languages_listbox.delete(selection[0])
 
 
# добавление нового элемента
def add():
    new_language = language_entry.get()
    languages_listbox.insert(0, new_language)


spisok=[]

#Create the connection object   
con = sql.connect("users.db")
#creating the cursor object 
cur = con.cursor() 
 
try: 
    #Reading the Employee data     
    cur.execute("select * from Пользователи") 
 
    #fetching the rows from the cursor object 
    result = cur.fetchall() 
    #printing the result 
     
    for x in result: 
        spisok.append(x); 
except: 
    con.rollback() 
print(spisok)
con.close() 

root = Tk()
root.title("METANIT.COM")
root.geometry("300x250")
root.columnconfigure(index=0, weight=4)
root.columnconfigure(index=1, weight=1)
root.rowconfigure(index=0, weight=1)
root.rowconfigure(index=1, weight=3)
root.rowconfigure(index=2, weight=1)
 
# текстовое поле и кнопка для добавления в список
language_entry = ttk.Entry()
language_entry.grid(column=0, row=0, padx=6, pady=6, sticky=EW)
ttk.Button(text="Добавить", command=add).grid(column=1, row=0, padx=6, pady=6)
 
# создаем список

sp_var=Variable(value=spisok)
languages_listbox = Listbox(listvariable=sp_var)
languages_listbox.grid(row=1, column=0, columnspan=2, sticky=EW, padx=5, pady=5)
 
# добавляем в список начальные элементы
#languages_listbox.insert(END, "Python")
#languages_listbox.insert(END,"C#")
 
ttk.Button(text="Удалить", command=delete).grid(row=2, column=1, padx=5, pady=5)
 
root.mainloop()
