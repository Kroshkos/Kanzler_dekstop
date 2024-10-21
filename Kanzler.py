import tkinter
import tkinter as tk
from tkinter import *
from tkinter import ttk
import tkinter.ttk as ttk
from tkinter.messagebox import showwarning
from tkinter.ttk import Progressbar
import sqlite3
import sqlite3 as sql
import time
import requests
from random import randint
#«Канцлер»
pp_entry=""
pp_entry_1=""
pp_entry_2=""
pp_entry_3=""
pp_entry_4=""
pp_entry_5=""
pp_entry_6=""
pp_entry_7=""
pp_entry_8=""
pp_entry_9=""
pp_entry_10=""
pp_entry_11=""
pp_entry_12=""
pp_entry_13=""
pp_entry_14=""
pp_entry_15=""
pp_entry_16=""
pp_entry_17=""
pp_entry_18=""
pp_entry_19=""
pp_entry_20=""
pp_entry_21=""
pp_entry_22=""
pp_entry_23=""
pp_entry_24=""
pp_entry_25=""
pp_entry_26=""
pp_entry_27=""
pp_entry_28=""
pp_entry_29=""
pp_entry_30=""
pp_entry_31=""
pp_entry_32=""
pp_entry_33=""
pp_entry_34=""
pp_entry_35=""
p=5
text1=""
prov_pr=""
def help_window():                                                       # Открытие формы помощь
    global hw
    hw=tkinter.Toplevel()
    hw.title("Канцлер (Помощь)")
    hw.geometry('300x100')
    help_lable_0=Label(hw)
    help_lable_0.pack()
    help_lable=Label(hw, text="При возникновении вопросов, жалоб, предложений\nпросьба обращаться по номеру\n+7(929)-827-32-59 Коршунов Константин")
    help_lable.pack()
    help_button=Button(hw, text="Написать разработчику", command=mail)
    help_button.pack()

def mail():
    hw.destroy()
    global mail_window
    mail_window=tkinter.Toplevel()
    mail_window.title("Связь с разработчиками")
    mail_window.geometry('400x300')
    text=Label(mail_window, text="Пожалуйста опишите свою проблему и оставьте свои контакты")
    text.pack()
    global text1
    text1 = Text(mail_window,width=42, height=15,)
    text1.pack()
    button_mail=Button(mail_window, text="Отправить", command=send_mail)
    button_mail.pack()

def send_mail():
    mes=text1.get(1.0, END)
    try:
        TOKEN = "6396524436:AAGyfi56OU_jTCg-W0K39_92hO1UhFqJBn4"
        chat_id = "1179013374"
        message = f"Сообщение от {nam}:\n{mes}"
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage?chat_id={chat_id}&text={message}"
        print(requests.get(url).json())
        showwarning(title="Канцлер", message="Сообщение отправлено!\nВ ближайшее время с Вами свяжутся")
        mail_window.destroy()
    except:
        showwarning(title="Канцлер", message="Отсутсвует подключение к интернету")
    text1.delete(0,'end')

def check_credentials():                                                 # Вход в систему
    username =login_entry.get()
    password =password_entry.get()
    if username=="":
        showwarning(title="Канцлер", message=f"Введите логин")
    else:
        if password=="":
            showwarning(title="Канцлер", message=f"Введите пароль")
        else:
            check_credentials_2()

def check_credentials_2():
    global username
    username =login_entry.get()
    password =password_entry.get()   
    con = sql.connect("users.db")
    cur = con.cursor()
    statement = f"SELECT Login from Пользователи WHERE Login='{username}' AND Password = '{password}' ;"
    cur.execute(statement)
    
    
    if not cur.fetchone():  # An empty result evaluates to False.
        cur.close()
        con.close()
        con = sql.connect("entrance.db")
        cur = con.cursor()
        named_tuple = time.localtime()
        time_string = time.strftime("%d/%m/%Y, %H:%M:%S", named_tuple)
        qerty="INSERT INTO log (Login,Password,Time) VALUES (?,?,?)"
        cur.execute(qerty,(username,password,time_string))
        con.commit()
        cur.close()
        con.close()
        global p
        p=p-1
        if p<=0:
            showwarning(title="Канцлер", message=f"""Доступ заблокирован!\nОбратитесь к разработчику
                                                     \n+7(929)-827-32-59\nКоршунов Константин""")
            con = sql.connect("users.db")
            cur = con.cursor()
            cur.execute("""DELETE from Пользователи WHERE Login=0""")
            con.commit()
            cur.close()
            con.close()
            notes="Доступ ограничен"
            con = sql.connect("entrance.db")
            cur = con.cursor()
            named_tuple = time.localtime()
            time_string = time.strftime("%d/%m/%Y, %H:%M:%S", named_tuple)
            qerty="INSERT INTO log (Time,Notes) VALUES (?,?)"
            cur.execute(qerty,(time_string, notes))
            con.commit()
            cur.close()
            con.close()
            avtoriz.destroy()

        else:
            if p==1:
                showwarning(title="Канцлер", message=f"Неверный логин или пароль!\nОсталась {p} попытка")
            else:
                showwarning(title="Канцлер", message=f"Неверный логин или пароль!\nОсталось {p} попытки")
        

        
    else:
        check_credentials_4()


def check_credentials_4():
    if username=="1" or username=="2":
        check_credentials_6()
    else:
        check_credentials_5()

def check_credentials_5():
        zag_menu=Tk()
        zag_menu.title("Канцлер")
        zag_menu.geometry('300x200')
        zag_menu.pb=Progressbar(zag_menu, orient=HORIZONTAL, mode="determinate", length=300)
        log=login_entry.get()
        con1 = sql.connect("users.db")
        cur1 = con1.cursor()
        dn = "SELECT Dolshnost, Name from Пользователи WHERE Login=?"
        cur1.execute(dn, (log,))
        result=cur1.fetchone()
        cur1.close()
        con1.close()
        global nam
        dolsh, nam= result
        con = sql.connect("entrance.db")
        cur = con.cursor()
        named_tuple = time.localtime()
        time_string = time.strftime("%d/%m/%Y, %H:%M:%S", named_tuple)
        qerty="INSERT INTO log (Login,Name,Dolshnost,Time) VALUES (?,?,?,?)"
        cur.execute(qerty,(username,nam,dolsh,time_string))
        con.commit()
        cur.close()
        con.close()
        gm_label = Label(zag_menu, text=f"{nam}, добро пожаловать!  ")
        gm_label.pack()
        gm0_label = Label(zag_menu, text="           ")
        gm0_label.pack()
        gm1_label = Label(zag_menu, text="""Перед вами уникальная система «Канцлер»\nразработанная K&GSOFTWARE для 2 факультета""")
        gm1_label.pack()
        gm20_label = Label(zag_menu, text="           ")
        gm20_label.pack()
        gm3_label = Label(zag_menu, text=f"Ваша должность: {dolsh}")
        gm3_label.pack()       
        zag_menu.pb.place(relheight=0.1, y=160)
        from time import sleep
        for i in range(101):
            zag_menu.pb.configure(value=i)
            zag_menu.pb.update()
            sleep(0.05)
        avtoriz.destroy()
        glav_window()
        try:
            TOKEN = "6396524436:AAGyfi56OU_jTCg-W0K39_92hO1UhFqJBn4"
            chat_id = "1179013374"
            message = f"Был выполнен вход\nПользователь: {nam}\nДата и время:{time_string}"
            url = f"https://api.telegram.org/bot{TOKEN}/sendMessage?chat_id={chat_id}&text={message}"
            print(requests.get(url).json())
        except:
            pass
        zag_menu.destroy()

def check_credentials_6():
        zag_menu=Tk()
        zag_menu.title("Канцлер")
        zag_menu.geometry('300x200')
        zag_menu.pb=Progressbar(zag_menu, orient=HORIZONTAL, mode="determinate", length=300)
        log=login_entry.get()
        con1 = sql.connect("users.db")
        cur1 = con1.cursor()
        dn = "SELECT Dolshnost, Name, Rights from Пользователи WHERE Login=?"
        cur1.execute(dn, (log,))
        result=cur1.fetchone()
        cur1.close()
        con1.close()
        global nam
        global dolsh
        dolsh, nam, rights= result
        con = sql.connect("entrance.db")
        cur = con.cursor()
        named_tuple = time.localtime()
        time_string = time.strftime("%d/%m/%Y, %H:%M:%S", named_tuple)
        qerty="INSERT INTO log (Login,Name,Dolshnost,Time) VALUES (?,?,?,?)"
        cur.execute(qerty,(username,nam,dolsh,time_string))
        con.commit()
        cur.close()
        con.close()
        gm_label = Label(zag_menu, text=f"{nam}, добро пожаловать!  ")
        gm_label.pack()
        gm0_label = Label(zag_menu, text="           ")
        gm0_label.pack()
        gm1_label = Label(zag_menu, text="""Напоминаем, что все Ваши действия фиксируются!""")
        gm1_label.pack()
        gm20_label = Label(zag_menu, text="           ")
        gm20_label.pack()
        gm3_label = Label(zag_menu, text=f"Ваша должность: {dolsh}")
        gm3_label.pack()
        gm3_label = Label(zag_menu, text=f"Ваши права: {rights}")
        gm3_label.pack()        
        zag_menu.pb.place(relheight=0.1, y=160)
        from time import sleep
        for i in range(101):
            zag_menu.pb.configure(value=i)
            zag_menu.pb.update()
            sleep(0.05)
        avtoriz.destroy()
        glav_window_admin()
        try:
            TOKEN = "6396524436:AAGyfi56OU_jTCg-W0K39_92hO1UhFqJBn4"
            chat_id = "1179013374"
            message = f"Был выполнен вход\nПользователь: {nam}\nДата и время:{time_string}"
            url = f"https://api.telegram.org/bot{TOKEN}/sendMessage?chat_id={chat_id}&text={message}"
            print(requests.get(url).json())
        except:
            pass
        zag_menu.destroy()

def glav_window():                                                       # Главное меню
    glav_menu=Tk()
    glav_menu.title("Канцлер")
    glav_menu.state('zoomed')
    bg1=PhotoImage(file="image\\fon2.png")
    lable_fon1=Label(glav_menu, image=bg1)
    lable_fon1.image=bg1
    lable_fon1.place(x=0,y=0)
                                                                                                    # кнопки меню
    vvod_dan=Button(glav_menu, text="ВВЕСТИ ДАННЫЕ", font="Times 15", command=vd)
    vvod_dan.place(relx=0.15, y=200)
    vvod_dan.configure(width= 30, height=2)
    poisk_kurs=Button(glav_menu, text="ПОИСК ПО КУРСАМ", font="Times 15", command=pk)
    poisk_kurs.place(relx=0.15, y=265)
    poisk_kurs.configure(width= 30, height=2)
    poisk_person=Button(glav_menu, text="ПОИСК ПО КУРСАНТУ", font="Times 15", command=pp)
    poisk_person.place(relx=0.15, y=330)
    poisk_person.configure(width= 30, height=2)
    stat_dan=Button(glav_menu, text="СТАТИСТИЧЕСКИЕ \n ДАННЫЕ", font="Times 15", command=sd)
    stat_dan.place(relx=0.15, y=395)
    stat_dan.configure(width= 30, height=2)
    otch_doc=Button(glav_menu, text="ОТЧЕТНЫЕ \n ДОКУМЕНТЫ", font="Times 15", command=od)
    otch_doc.place(relx=0.15, y=460)
    otch_doc.configure(width= 30, height=2)
    help_1=Button(glav_menu, text="Помощь", command=help_window,width=15)
    help_1.place(relx=0.95 ,y=675, width=60)
                                                                                                    # надписи
    prog0_label = Label(glav_menu, text="База данных\nличного состава", font="Times 40", bg="#A2D9F7")
    prog0_label.place(relx=0.17, y=25)
    prog2_label = Label(glav_menu, text="г. Санкт-Петербург, 2023 год", bg="#A2D9F7")
    prog2_label.place(relx=0.45, y=655)
    prog3_label = Label(glav_menu, text="K&GSOFTWARE", bg="#A2D9F7")
    prog3_label.place(relx=0.48, y=675)

def glav_window_admin():                                                 # Главное меню разработчика
    glav_menu=Tk()
    glav_menu.title("Канцлер")
    glav_menu.state('zoomed')
    bg1=PhotoImage(file="image\\fon2.png")
    lable_fon1=Label(glav_menu, image=bg1)
    lable_fon1.image=bg1
    lable_fon1.place(x=0,y=0)
                                                                                                    # кнопки меню
    vvod_dan=Button(glav_menu, text="ВВЕСТИ ДАННЫЕ", font="Times 15", command=vd)
    vvod_dan.place(relx=0.15, y=200)
    vvod_dan.configure(width= 30, height=2)
    poisk_kurs=Button(glav_menu, text="ПОИСК ПО КУРСАМ", font="Times 15", command=pk)
    poisk_kurs.place(relx=0.15, y=265)
    poisk_kurs.configure(width= 30, height=2)
    poisk_person=Button(glav_menu, text="ПОИСК ПО КУРСАНТУ", font="Times 15", command=pp)
    poisk_person.place(relx=0.15, y=330)
    poisk_person.configure(width= 30, height=2)
    stat_dan=Button(glav_menu, text="СТАТИСТИЧЕСКИЕ \n ДАННЫЕ", font="Times 15", command=sd)
    stat_dan.place(relx=0.15, y=395)
    stat_dan.configure(width= 30, height=2)
    otch_doc=Button(glav_menu, text="ОТЧЕТНЫЕ \n ДОКУМЕНТЫ", font="Times 15", command=od)
    otch_doc.place(relx=0.15, y=460)
    otch_doc.configure(width= 30, height=2)
    admins=Button(glav_menu, text="ПОЛЬЗОВАТЕЛИ", font="Times 15", command=ad_window)
    admins.place(relx=0.15, y=525)
    admins.configure(width= 30, height=2)
    if username=="1":
        history=Button(glav_menu, text="ИСТОРИЯ", font="Times 15", command=history_window)
        history.place(relx=0.15, y=590)
        history.configure(width= 30, height=2)
    help_1=Button(glav_menu, text="Помощь", command=help_window)
    help_1.place(relx=0.95 ,y=10, width=60)
                                                                                                    # надписи
    prog0_label = Label(glav_menu, text="База данных\nличного состава", font="Times 40", bg="#A2D9F7")
    prog0_label.place(relx=0.17, y=25)
    prog2_label = Label(glav_menu, text="г. Санкт-Петербург, 2023 год", bg="#A2D9F7")
    prog2_label.place(relx=0.45, y=655)
    prog3_label = Label(glav_menu, text="K&GSOFTWARE", bg="#A2D9F7")
    prog3_label.place(relx=0.48, y=675)

def ad_window():                                                         # Открытие формы "Пользователи"
    global ad
    ad=tkinter.Toplevel()
    ad.title("Канцлер")
    ad.state('zoomed')
    bg_ad=PhotoImage(file="image\\fon2.png")
    lable_fon_ad=Label(ad, image=bg_ad)
    lable_fon_ad.image=bg_ad
    lable_fon_ad.place(x=0,y=0)
    help_1=Button(ad, text="Помощь", command=help_window)
    help_1.place(relx=0.95 ,y=10, width=60)
    exit=Button(ad, text="В главное меню", command=ad.destroy)
    exit.place(relx=0.9, y=650)
    #kol_admin=Label(ad, text=f"Пользователей: {len(result)-1}", bg="#A2D9F7")
    #kol_admin.place(relx=0.04, y=200)
    tree_ad()

def tree_ad():
    tree = ttk.Treeview(ad)
    tree.pack(padx=100,pady=100)
#define our column
    tree['columns'] = ("Логин","Пароль","Должность","Имя","Доступ")
# format our column
    tree.column("#0", width=0,  stretch=NO)
    tree.column("Логин",anchor=CENTER, width=100)
    tree.column("Пароль",anchor=CENTER,width=100)
    tree.column("Должность",anchor=CENTER,width=150)
    tree.column("Имя",anchor=CENTER, width=150)
    tree.column("Доступ",anchor=CENTER,width=100)
#Create Headings 
    tree.heading("#0",text="",anchor=CENTER)
    tree.heading("Логин", text="Логин")
    tree.heading("Пароль", text="Пароль")
    tree.heading("Должность", text="Должность")
    tree.heading("Имя", text="Имя")
    tree.heading("Доступ", text="Права")
#add data 
    con1 = sql.connect("users.db")
    cur1 = con1.cursor()
    dn = "SELECT * from Пользователи"
    cur1.execute(dn)
    result=cur1.fetchall()
    for res in result:
        tree.insert("", END, values=res)
    tree.pack()

    frame = Frame(ad)
    frame.pack(pady=20)
    #labels
    playerid= Label(frame,text = "Логин")
    playerid.grid(row=0,column=0 )

    playername = Label(frame,text="Пароль")
    playername.grid(row=0,column=1)

    playerrank = Label(frame,text="Должность")
    playerrank.grid(row=0,column=2)

    playerrank = Label(frame,text="Имя")
    playerrank.grid(row=0,column=3)

    playerrank = Label(frame,text="Права")
    playerrank.grid(row=0,column=4)
#Entry boxes
    global ad_entry
    global ad_entry1
    global ad_entry2
    global ad_entry3
    global ad_entry4
    ad_entry= Entry(frame,width=23)
    ad_entry.grid(row= 1, column=0)
    ad_entry1 = Entry(frame,width=23)
    ad_entry1.grid(row=1,column=1)
    ad_entry2 = Entry(frame,width=23)
    ad_entry2.grid(row=1,column=2)
    ad_entry3 = Entry(frame,width=23)
    ad_entry3.grid(row=1,column=3)
    ad_entry4 = Entry(frame,width=23)
    ad_entry4.grid(row=1,column=4)
#Select Record
    def select_record():
    #clear entry boxes
        ad_entry.delete(0,END)
        ad_entry1.delete(0,END)
        ad_entry2.delete(0,END)
        ad_entry3.delete(0,END)
        ad_entry4.delete(0,END)
    #grab record
        selected=tree.focus()
    #grab record values
        values = tree.item(selected,'values')
    #temp_label.config(text=selected)
    #output to entry boxes
        ad_entry.insert(0,values[0])
        ad_entry1.insert(0,values[1])
        ad_entry2.insert(0,values[2])
        ad_entry3.insert(0,values[3])
        ad_entry4.insert(0,values[4])
#save Record
    def update_record():
        selected=tree.focus()
    #save new data 
        tree.item(selected,text="",values=(ad_entry.get(),ad_entry1.get(),ad_entry2.get(),ad_entry3.get(),ad_entry4.get()))
    
   #clear entry boxes
        ad_entry.delete(0,END)
        ad_entry1.delete(0,END)
        ad_entry2.delete(0,END)
        ad_entry3.delete(0,END)
        ad_entry4.delete(0,END)

#Buttons
    select_button = Button(ad,text="Select Record", command=select_record)
    select_button.pack(pady =10)

    edit_button = Button(ad,text="Сохранить",command=ad_add)
    edit_button.pack(pady = 10)

def ad_add():
    vod1=ad_entry.get()
    vod2=ad_entry1.get()
    vod3=ad_entry2.get()
    vod4=ad_entry3.get()
    vod5=ad_entry4.get()
    con = sql.connect("users.db")
    cursor=con.cursor()
    qerty="INSERT INTO Пользователи (Login, Password, Dolshnost, Name, Rights) VALUES (?,?,?,?,?)"
    cursor.execute(qerty,(vod1, vod2, vod3, vod4, vod5))
    con.commit()
    cursor.close()
    con.close()
    ad_entry.delete(0,END)
    ad_entry1.delete(0,END)
    ad_entry2.delete(0,END)
    ad_entry3.delete(0,END)
    ad_entry4.delete(0,END)
    con = sql.connect("entrance.db")
    cur = con.cursor()
    named_tuple = time.localtime()
    time_string = time.strftime("%d/%m/%Y, %H:%M:%S", named_tuple)
    qerty="INSERT INTO log (Login,Name,Dolshnost,Time,Notes) VALUES (?,?,?,?,?)"
    notes=f"Был добавлен пользователь {vod1}"
    cur.execute(qerty,(username,nam,dolsh,time_string,notes))
    con.commit()
    cur.close()
    con.close()
    con1 = sql.connect("users.db")
    cur1 = con1.cursor()
    dn = "SELECT * from Пользователи"
    cur1.execute(dn)
    result=cur1.fetchall()
    
    kol_admin=Label(ad, text=f"Пользователей: {len(result)-1}", bg="#A2D9F7")
    kol_admin.place(relx=0.04, y=200)




def ad_delete():
    vod1=ad_entry4.get()
    con = sql.connect("users.db")
    cur = con.cursor()
    cur.execute(f"DELETE from Пользователи WHERE Login={vod1}")
    con.commit()
    cur.close()
    con.close()
    ad_entry4.delete(0,'end')
    con = sql.connect("entrance.db")
    cur = con.cursor()
    named_tuple = time.localtime()
    time_string = time.strftime("%d/%m/%Y, %H:%M:%S", named_tuple)
    qerty="INSERT INTO log (Login,Name,Dolshnost,Time,Notes) VALUES (?,?,?,?,?)"
    notes=f"Был удалён пользователь {vod1}"
    cur.execute(qerty,(username,nam,dolsh,time_string,notes))
    con.commit()
    cur.close()
    con.close()
    con1 = sql.connect("users.db")
    cur1 = con1.cursor()
    dn = "SELECT * from Пользователи"
    cur1.execute(dn)
    result=cur1.fetchall()
    
    kol_admin=Label(ad, text=f"Пользователей: {len(result)-1}", bg="#A2D9F7")
    kol_admin.place(relx=0.04, y=200)

def history_window():
    hi=tkinter.Toplevel()
    hi.title("Канцлер")
    hi.state('zoomed')
    bg_hi=PhotoImage(file="image\\fon2.png")
    lable_fon_hi=Label(hi, image=bg_hi)
    lable_fon_hi.image=bg_hi
    lable_fon_hi.place(x=0,y=0)
    help_1=Button(hi, text="Помощь", command=help_window)
    help_1.place(relx=0.95 ,y=10, width=60)
    exit=Button(hi, text="В главное меню", command=hi.destroy)
    exit.place(relx=0.9, y=650)

def vd():                                                             #Открытие формы "Ввод данных"    
    vd=tkinter.Toplevel()                                                                          #Text(vd,width=20, height=5,)
    vd.title("Канцлер")
    vd.state('zoomed')
    bg_vd=PhotoImage(file="image\\fon2.png")
    lable_fon_vd=Label(vd, image=bg_vd)
    lable_fon_vd.image=bg_vd
    lable_fon_vd.place(x=0,y=0)
    prog_label_vd = Label(vd, text="Ввод данных ", font="Times 25", bg="#A2D9F7")
    prog_label_vd.place(relx=0.17, y=10)
    vd_exit=Button(vd, text="В главное меню", command=vd.destroy)
    vd_exit.place(relx=0.9, y=650)
    dobav_button=Button(vd, text="Добавить", command=vod)
    dobav_button.place(relx=0.85, y=650)
    help_1=Button(vd, text="Помощь", command=help_window)
    help_1.place(relx=0.95 ,y=10, width=60)

    global pp_entry_0
    pp_lable_0=Label(vd, text="Курс", bg="#A2D9F7")
    spisok1=["1","2","3","4","5","6"]
    spisok1_var=StringVar(value=spisok1[0])
    pp_entry_0_0=ttk.Combobox(vd, textvariable=spisok1_var, values=spisok1)
    pp_entry_0=pp_entry_0_0.get()
    global pp_entry_1
    pp_lable_1=Label(vd, text="Внутрений номер", bg="#A2D9F7")
    pp_entry_1=Entry(vd, width=23)
    global pp_entry_2
    pp_lable_2=Label(vd, text="Номер по ШДК", bg="#A2D9F7")
    pp_entry_2=Entry(vd, width=23)
    global pp_entry_3
    pp_lable_3=Label(vd, text="Имя", bg="#A2D9F7")
    pp_entry_3=Entry(vd, width=23)
    global pp_entry_4
    pp_lable_4=Label(vd, text="Фамилия", bg="#A2D9F7")
    pp_entry_4=Entry(vd, width=23)
    global pp_entry_5
    pp_lable_5=Label(vd, text="Отчество", bg="#A2D9F7")
    pp_entry_5=Entry(vd, width=23)
    global pp_entry_6
    pp_lable_6=Label(vd, text="Дата рождения", bg="#A2D9F7")
    pp_entry_6=Entry(vd, width=23)
    global pp_entry_7
    pp_lable_7=Label(vd, text="Место рождения", bg="#A2D9F7")
    pp_entry_7=Entry(vd, width=23)
    global pp_entry_8
    pp_lable_8=Label(vd, text="Гражданство", bg="#A2D9F7")
    spisok2=["Российское"]
    spisok2_var=StringVar(value=spisok2[0])
    pp_entry_8_0=ttk.Combobox(vd, textvariable=spisok2_var, values=spisok2)
    pp_entry_8=pp_entry_8_0.get()
    global pp_entry_9
    pp_lable_9=Label(vd, text="Национальность", bg="#A2D9F7")
    pp_entry_9=Entry(vd, width=23)
    global pp_entry_10
    pp_lable_10=Label(vd, text="Вероисповедание", bg="#A2D9F7")
    spisok3=["Христианство","Ислам","Буддизм","Иудаизм","Конфунцианство","Индуизм"]
    spisok3_var=StringVar(value=spisok3[0])
    pp_entry_10_0=ttk.Combobox(vd, textvariable=spisok3_var, values=spisok3)
    pp_entry_10=pp_entry_10_0.get()
    global pp_entry_11
    pp_lable_11=Label(vd, text="Социальное\nпроисхождение", bg="#A2D9F7")
    pp_entry_11=Entry(vd, width=23)
    global pp_entry_12
    pp_lable_12=Label(vd, text="Состав семьи", bg="#A2D9F7")
    spisok4=["Полная","Не полная","Родители в разводе"]
    spisok4_var=StringVar(value=spisok4[0])
    pp_entry_12_0=ttk.Combobox(vd, textvariable=spisok4_var, values=spisok4)
    pp_entry_12=pp_entry_12_0.get()
    global pp_entry_13
    pp_lable_13=Label(vd, text="Количество детей в семье", bg="#A2D9F7")
    spisok5=["1","2","3","4","5"]
    spisok5_var=StringVar(value=spisok5[0])
    pp_entry_13_0=ttk.Combobox(vd, textvariable=spisok5_var, values=spisok5)
    pp_entry_13=pp_entry_13_0.get()
    global pp_entry_14
    pp_lable_14=Label(vd, text="Сведения о неблагопо-\nлучных родственниках", bg="#A2D9F7")
    pp_entry_14=Entry(vd, width=23)
    global pp_entry_15
    pp_lable_15=Label(vd, text="Семейное положение", bg="#A2D9F7")
    spisok6=["Холост","Женат","Разведён"]
    spisok6_var=StringVar(value=spisok6[0])
    pp_entry_15_0=ttk.Combobox(vd, textvariable=spisok6_var, values=spisok6)
    pp_entry_15=pp_entry_15_0.get()
    global pp_entry_16
    pp_lable_16=Label(vd, text="Тип учебного заведения", bg="#A2D9F7")
    pp_entry_16=Entry(vd, width=23)
    global pp_entry_17
    pp_lable_17=Label(vd, text="Наименование учебного\nзаведения", bg="#A2D9F7")
    pp_entry_17=Entry(vd, width=23)
    global pp_entry_18
    pp_lable_18=Label(vd, text="Балл по химии", bg="#A2D9F7")
    pp_entry_18=Entry(vd, width=23)
    global pp_entry_19
    pp_lable_19=Label(vd, text="Балл по биологии", bg="#A2D9F7")
    pp_entry_19=Entry(vd, width=23)
    global pp_entry_20
    pp_lable_20=Label(vd, text="Балл по русскому языку", bg="#A2D9F7")
    pp_entry_20=Entry(vd, width=23)
    global pp_entry_21
    pp_lable_21=Label(vd, text="Балл по ФП", bg="#A2D9F7")
    pp_entry_21=Entry(vd, width=23)
    global pp_entry_22
    pp_lable_22=Label(vd, text="Сумма баллов", bg="#A2D9F7")
    pp_entry_22=Entry(vd, width=23)
    global pp_entry_23
    pp_lable_23=Label(vd, text="Группа ПФО", bg="#A2D9F7")
    spisok8=["1 группа","2 группа","3 группа","4 группа"]
    spisok8_var=StringVar(value=spisok8[0])
    pp_entry_23_0=ttk.Combobox(vd, textvariable=spisok8_var, values=spisok8)
    pp_entry_23=pp_entry_23_0.get()
    global pp_entry_24
    pp_lable_24=Label(vd, text="Средний балл аттестата", bg="#A2D9F7")
    pp_entry_24=Entry(vd, width=23)
    global pp_entry_25
    pp_lable_25=Label(vd, text="Учебные достижения", bg="#A2D9F7")
    pp_entry_25=Entry(vd, width=23)
    global pp_entry_26
    pp_lable_26=Label(vd, text="Доп. образования", bg="#A2D9F7")
    pp_entry_26=Entry(vd, width=23)
    global pp_entry_27
    pp_lable_27=Label(vd, text="Род деятельности до\nвоенной службы", bg="#A2D9F7")
    pp_entry_27=Entry(vd, width=23)
    global pp_entry_28
    pp_lable_28=Label(vd, text="Судимость родственников", bg="#A2D9F7")
    pp_entry_28=Entry(vd, width=23)
    global pp_entry_29
    pp_lable_29=Label(vd, text="Наличие вредных\nпривычек", bg="#A2D9F7")
    pp_entry_29=Entry(vd, width=23)
    global pp_entry_30
    pp_lable_30=Label(vd, text="Общее состояние здоровья", bg="#A2D9F7")
    pp_entry_30=Entry(vd, width=23)
    global pp_entry_31
    pp_lable_31=Label(vd, text="Спортивные, военно-\nприкладные разряды", bg="#A2D9F7")
    pp_entry_31=Entry(vd, width=23)
    global pp_entry_32
    pp_lable_32=Label(vd, text="Интересы, увлечения", bg="#A2D9F7")
    pp_entry_32=Entry(vd, width=23)
    global pp_entry_33
    pp_lable_33=Label(vd, text="Особые умения, навыки", bg="#A2D9F7")
    pp_entry_33=Entry(vd, width=23)
    global pp_entry_34
    pp_lable_34=Label(vd, text="Социометрические\nпоказатели", bg="#A2D9F7")
    pp_entry_34=Entry(vd, width=23)
    global pp_entry_35
    pp_lable_35=Label(vd, text="Данные отца", bg="#A2D9F7")
    pp_entry_35=Entry(vd, width=23)
    global pp_entry_36
    pp_lable_36=Label(vd, text="Данные матери", bg="#A2D9F7")
    pp_entry_36=Entry(vd, width=23)
    global pp_entry_37
    pp_lable_37=Label(vd, text="Данные родственников", bg="#A2D9F7")
    pp_entry_37=Entry(vd, width=23)
    global pp_entry_38
    pp_lable_38=Label(vd, text="Номер телефона", bg="#A2D9F7")
    pp_entry_38=Entry(vd, width=23)
    global pp_entry_39
    pp_lable_39=Label(vd, text="Адрес электронной почты", bg="#A2D9F7")
    pp_entry_39=Entry(vd, width=23)
    # расположение объектов
    # 1 столбец
    pp_lable_0.place(x=30,y=150)
    pp_entry_0_0.place(x=30,y=169)
    pp_lable_1.place(x=30,y=190)
    pp_entry_1.place(x=30,y=209)
    pp_lable_2.place(x=30,y=230)
    pp_entry_2.place(x=30,y=249)
    pp_lable_3.place(x=30,y=270)
    pp_entry_3.place(x=30,y=289)
    pp_lable_4.place(x=30,y=310)
    pp_entry_4.place(x=30,y=329)
    pp_lable_5.place(x=30,y=350)
    pp_entry_5.place(x=30,y=369)
    pp_lable_6.place(x=30,y=390)
    pp_entry_6.place(x=30,y=409)
    pp_lable_7.place(x=30,y=430)
    pp_entry_7.place(x=30,y=449)
    pp_lable_8.place(x=30,y=470)
    pp_entry_8_0.place(x=30,y=489)
    pp_lable_9.place(x=30,y=510)
    pp_entry_9.place(x=30,y=529)
    pp_lable_10.place(x=30,y=550)
    pp_entry_10_0.place(x=30,y=569)
    pp_lable_11.place(x=52,y=590)
    pp_entry_11.place(x=30,y=624)
    # 2 столбец
    pp_lable_12.place(x=200,y=150)
    pp_entry_12_0.place(x=200,y=169)
    pp_lable_13.place(x=200,y=190)
    pp_entry_13_0.place(x=200,y=209)
    pp_lable_14.place(x=200,y=233)
    pp_entry_14.place(x=200,y=269)
    pp_lable_15.place(x=200,y=289)
    pp_entry_15_0.place(x=200,y=308)
    pp_lable_16.place(x=200,y=329)
    pp_entry_16.place(x=200,y=348)
    pp_lable_17.place(x=200,y=372)
    pp_entry_17.place(x=200,y=409)
    pp_lable_18.place(x=200,y=430)
    pp_entry_18.place(x=200,y=449)
    pp_lable_19.place(x=200,y=470)
    pp_entry_19.place(x=200,y=489)
    pp_lable_20.place(x=200,y=510)
    pp_entry_20.place(x=200,y=529)
    pp_lable_21.place(x=200,y=550)
    pp_entry_21.place(x=200,y=569)
    pp_lable_22.place(x=200,y=590)
    pp_entry_22.place(x=200,y=609)
    # 3 столбец
    pp_lable_23.place(x=370,y=150)
    pp_entry_23_0.place(x=370,y=169)
    pp_lable_24.place(x=370,y=190)
    pp_entry_24.place(x=370,y=209)
    pp_lable_25.place(x=370,y=230)
    pp_entry_25.place(x=370,y=249)
    pp_lable_26.place(x=370,y=270)
    pp_entry_26.place(x=370,y=289)
    pp_lable_27.place(x=383,y=310)
    pp_entry_27.place(x=370,y=348)
    pp_lable_28.place(x=370,y=369)
    pp_entry_28.place(x=370,y=390)
    pp_lable_29.place(x=390,y=412)
    pp_entry_29.place(x=370,y=449)
    pp_lable_30.place(x=370,y=470)
    pp_entry_30.place(x=370,y=489)
    pp_lable_31.place(x=370,y=515)
    pp_entry_31.place(x=370,y=550)
    pp_lable_32.place(x=370,y=571)
    pp_entry_32.place(x=370,y=590)
    pp_lable_33.place(x=370,y=611)
    pp_entry_33.place(x=370,y=630)
    # 3 столбец
    pp_lable_34.place(x=555,y=150)
    pp_entry_34.place(x=540,y=190)
    pp_lable_35.place(x=540,y=209)
    pp_entry_35.place(x=540,y=230)
    pp_lable_36.place(x=540,y=251)
    pp_entry_36.place(x=540,y=270)
    pp_lable_37.place(x=540,y=291)
    pp_entry_37.place(x=540,y=310)
    pp_lable_38.place(x=540,y=331)
    pp_entry_38.place(x=540,y=350)
    pp_lable_39.place(x=540,y=371)
    pp_entry_39.place(x=540,y=390)
    gor_label_vd = Label(vd, text="г. Санкт-Петербург, 2023 год", bg="#A2D9F7")
    gor_label_vd.place(relx=0.45, y=655)
    rasb_label_vd = Label(vd, text="K&GSOFTWARE", bg="#A2D9F7")
    rasb_label_vd.place(relx=0.48, y=675)

def vod():
    vod3=pp_entry_3.get(1.0, END)
    print(vod3)
    con = sql.connect("sqlite_python.db")
    cursor=con.cursor()
    qerty="INSERT INTO osnova Имя VALUES ?"
    cursor.execute(qerty,vod3)
    #qerty1="INSERT INTO ychoba (ВН, Анатомия, Биология) VALUES (?,?,?)"
    #cursor1.execute(qerty1,(perskey,anz,bioz))
    con.commit()
    cursor.close()
    con.close()
    pp_entry_1.delete(0,'end')
    pp_entry_2.delete(0,'end')
    pp_entry_3.delete(0,'end')
    pp_entry_4.delete(0,'end')
    pp_entry_5.delete(0,'end')
    pp_entry_6.delete(0,'end')
    pp_entry_7.delete(0,'end')
    pp_entry_9.delete(0,'end')
    pp_entry_10.set('')
    pp_entry_12.delete(0,'end')
    pp_entry_13.delete(0,'end')
    pp_entry_14.delete(0,'end')
    pp_entry_15.delete(0,'end')
    pp_entry_16.delete(0,'end')
    pp_entry_17.delete(0,'end')
    pp_entry_18.delete(0,'end')
    pp_entry_19.delete(0,'end')
    pp_entry_20.delete(0,'end')
    pp_entry_21.delete(0,'end')
    pp_entry_22.delete(0,'end')
    pp_entry_23.delete(0,'end')
    pp_entry_24.delete(0,'end')
    pp_entry_25.delete(0,'end')
    pp_entry_26.delete(0,'end')
    pp_entry_27.delete(0,'end')
    pp_entry_28.delete(0,'end')
    pp_entry_29.delete(0,'end')
    pp_entry_30.delete(0,'end')
    pp_entry_31.delete(0,'end')
    pp_entry_32.delete(0,'end')
    pp_entry_33.delete(0,'end')
    pp_entry_34.delete(0,'end')
    pp_entry_35.delete(0,'end')

def pk():                                                             #Открытие формы "Поиск по курсам"
    pk=tkinter.Toplevel()
    pk.title("Канцлер")
    pk.state('zoomed')
    bg_pk=PhotoImage(file="image\\fon2.png")
    lable_fon_pk=Label(pk, image=bg_pk)
    lable_fon_pk.image=bg_pk
    lable_fon_pk.place(x=0,y=0)
    prog_label_pk = Label(pk, text="Поиск по курсам", font="Times 25", bg="#A2D9F7")
    prog_label_pk.pack()
    pk_exit=Button(pk, text="В главное меню", command=pk.destroy)
    pk_exit.pack()
    help_1=Button(pk, text="Помощь", command=help_window)
    help_1.place(relx=0.95 ,y=10, width=60)
    gor_label_pk = Label(pk, text="г. Санкт-Петербург, 2023 год", bg="#A2D9F7")
    gor_label_pk.place(relx=0.45, y=655)
    rasb_label_pk = Label(pk, text="K&GSOFTWARE", bg="#A2D9F7")
    rasb_label_pk.place(relx=0.48, y=675) 

def pp():                                                             #Открытие формы "Поиск курсантов"
    pp=tkinter.Toplevel()
    pp.title("Канцлер")
    pp.state('zoomed')
    bg_pp=PhotoImage(file="image\\fon2.png")
    lable_fon_pp=Label(pp, image=bg_pp)
    lable_fon_pp.image=bg_pp
    lable_fon_pp.place(x=0,y=0)
    prog_label_pp = Label(pp, text="Поиск курсантов", font="Times 25", bg="#A2D9F7")
    prog_label_pp.pack()
    global pp_entry
    pp_entry=Entry(pp)
    pp_entry.pack()
    pp_poisk_Button=Button(pp, text="Поиск",command=pousk)
    pp_poisk_Button.pack()
    pp_exit=Button(pp, text="В главное меню", command=pp.destroy)
    pp_exit.pack()
    help_1=Button(pp, text="Помощь", command=help_window)
    help_1.place(relx=0.95 ,y=10, width=60)
    gor_label_pp = Label(pp, text="г. Санкт-Петербург, 2023 год", bg="#A2D9F7")
    gor_label_pp.place(relx=0.45, y=655)
    rasb_label_pp = Label(pp, text="K&GSOFTWARE", bg="#A2D9F7")
    rasb_label_pp.place(relx=0.48, y=675)

def pousk():
    pousk=Toplevel()
    pousk.title("Поиск по курсанту")
    pousk.state('zoomed')
    help_1=Button(pousk, text="Помощь", command=help_window)
    help_1.place(relx=0.95 ,y=10, width=60)
    log=pp_entry.get()
    con1 = sql.connect("users.db")
    cur1 = con1.cursor()
    dn = "SELECT Dolshnost, Name from Пользователи WHERE Login=?"
    cur1.execute(dn, (log,))
    result=cur1.fetchone()
    cur1.close()
    con1.close()
    dolsh, nam= result
    pp_lable1=Label(pousk, text=f'Имя {nam}')
    pp_lable2=Label(pousk, text=f'Должность {dolsh}')
    pp_lable1.pack()
    pp_lable2.pack()

def sd():                                                             #Открытие формы "Статические данные"
    sd=tkinter.Toplevel()
    sd.title("Канцлер")
    sd.state('zoomed')
    bg_sd=PhotoImage(file="image\\fon2.png")
    lable_fon_sd=Label(sd, image=bg_sd)
    lable_fon_sd.image=bg_sd
    lable_fon_sd.place(x=0,y=0)
    prog_label_sd = Label(sd, text="Статистические данные", font="Times 25", bg="#A2D9F7")
    prog_label_sd.pack()
    sd_exit=Button(sd, text="В главное меню",command=sd.destroy)
    sd_exit.pack()  
    help_1=Button(sd, text="Помощь", command=help_window)
    help_1.place(relx=0.95 ,y=10, width=60)
    gor_label_sd = Label(sd, text="г. Санкт-Петербург, 2023 год", bg="#A2D9F7")
    gor_label_sd.place(relx=0.45, y=655)
    rasb_label_sd = Label(sd, text="K&GSOFTWARE", bg="#A2D9F7")
    rasb_label_sd.place(relx=0.48, y=675)
    
def od():                                                             #Открытие формы "Отчетные документы"
    od=tkinter.Toplevel()
    od.title("Канцлер")
    od.state('zoomed')
    bg_od=PhotoImage(file="image\\fon2.png")
    lable_fon_od=Label(od, image=bg_od)
    lable_fon_od.image=bg_od
    lable_fon_od.place(x=0,y=0)
    prog_label_od = Label(od, text="Отчетные документы", font="Times 25", bg="#A2D9F7")
    prog_label_od.pack()
    od_exit=Button(od, text="В главное меню", command=od.destroy)
    od_exit.pack()
    help_1=Button(od, text="Помощь", command=help_window)
    help_1.place(relx=0.95 ,y=10, width=60)
    gor_label_od = Label(od, text="г. Санкт-Петербург, 2023 год", bg="#A2D9F7")
    gor_label_od.place(relx=0.45, y=655)
    rasb_label_od = Label(od, text="K&GSOFTWARE", bg="#A2D9F7")
    rasb_label_od.place(relx=0.48, y=675)
                                                                                    # Создаем графическое окно

avtoriz = Tk()
avtoriz.title("Канцлер")
avtoriz.state('zoomed')
bg=PhotoImage(file="image\\fon1.png")
lable_fon=Label(avtoriz, image=bg)
lable_fon.place(x=0,y=0)
                                                                                    # Логин

login_entry = Entry(avtoriz)
login_entry.place(relx=0.448, y=520)

                                                                                    # Пароль
password_entry = Entry(avtoriz, show="*")
password_entry.place(relx=0.448, y=550)

                                                                                    # Создаем кнопку для проверки
con = sql.connect("users.db")
cur = con.cursor()
statement = f"SELECT Login from Пользователи WHERE Login='0';"
cur.execute(statement)

if not cur.fetchone():
    showwarning(title="Канцлер", message=f"""Доступ заблокирован!\nОбратитесь к разработчику
                \n+7(929)-827-32-59\nКоршунов Константин""")
    cur.close()
    con.close()
else:# Создаем кнопку для проверки
    login_button = Button(avtoriz, text="Войти", command=check_credentials,width=15)    #check_credentials
    login_button.place(relx=0.451,y=580)
    cur.close()
    con.close()
                                                                                    # Запускаем главный цикл обработки событий
avtoriz.mainloop()