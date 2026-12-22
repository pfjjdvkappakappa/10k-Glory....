Guest Generator + Auto Bio (Termux)
===================================

এই generator কোনো website চালায় না এবং run করলে কোনো input prompt আসে না।
`guest_generator.py`-এর শুরুতে `BIO_TEXT` raw multiline setting আছে। ওইখানে
লেখা ও line break-টাই প্রতিটি account-এর Bio হিসেবে upload হবে। আপনার পাঠানো
color code, Unicode চিহ্ন ও backslash-গুলোও অপরিবর্তিত থাকবে। Bio বদলাতে ওই
constant edit করুন।

চালানোর নিয়ম:
1) Python package install করুন:
   pip install -r requirements.txt
2) generator চালান:
   python guest_generator.py
3) Run করলেই ৪টি Active account BD region-এ generate হবে এবং preset Bio বসবে।

Account record `accounts.json`-এ generator file-এর পাশেই save হবে। এতে account
password এবং token থাকে, তাই ফাইলটি ব্যক্তিগতভাবে রাখুন।
