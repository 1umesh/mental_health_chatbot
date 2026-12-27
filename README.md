22 dec
i include the lock system  and intent cheker 

23 dec 
test it , add long term mem and summary

my api took 
intent : 7.05s
reply : 5.93s
add_msg : 0.00s
addd_reply : 0.00s
send_msg : 0.89s
release lock : 0.00s
intent and reply taking to much time , we can either join them into one ,
use other model for intent

if just set the thought budget of intent to be 0 and it is running quite fast
also reussing old http connections 
lock : 0.00s
get message : 0.00s
intent : 0.64s
reply : 2.85s
add_msg : 0.00s
addd_reply : 0.00s
send_msg : 0.41s
release lock : 0.00s

total time drop from 15 sec to only 4-6 sec only 
this can be decrease if we remove or change intent

he can store hisotry only thing left is now storing summary of chats of user 

24 dec 
generate pdf according to user behaviour 

25 dec 
set alert for user 

26 dec 
according to plan ->user excersize chart 
what i did-> added episodes to make report , report making is still pending 


both usr excersize chart and set alert for user will be little bit tricky 
and making pdf is still pending , 
