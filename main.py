
Loading older messages…

আমার বিদ্যমান FB Profile Reels Assistant V1.0.0 অ্যাপটি ভালোভাবে পরীক্ষা করে প্রয়োজনীয় সব পরিবর্তন একসাথে করে দাও।

আমি নতুন করে অ্যাপ বানাতে বলছি না। আগের অ্যাপের কোনো ফিচার, ডেটা, ডিজাইন বা কার্যকারিতা নষ্ট না করে শুধু নিচের পরিবর্তনগুলো যোগ করবে।
১. Title ও Caption

    Title Optional থাকবে। প্রয়োজন হলে আমি নিজে লিখব, না হলে ফাঁকা থাকবে।
    ভিডিওর ফাইলের নাম কখনো Title হিসেবে আসবে না।
    Caption + Emoji + Hashtags সব একসাথে একটি Caption ফিল্ডে থাকবে।
    Video Manager-এ প্রতিটি ভিডিওর পাশে সম্পূর্ণ Caption, Emoji ও Hashtags দেখা যাবে।
    বড় Caption হলে সম্পূর্ণ লেখা দেখার ব্যবস্থা থাকবে।
    Caption Edit ও Save করা যাবে।
    TXT Caption Import-এর ---END--- নিয়ম, বাংলা লেখা, Emoji, একাধিক লাইন এবং ভিডিওর ক্রমানুসারে Caption Match করার ব্যবস্থা ঠিক রাখতে হবে।
    Caption ও Title আলাদাভাবে সংরক্ষণ করতে হবে।

২. প্রতিটি Profile-এর আলাদা Stop ও Resume

সর্বোচ্চ ৪টি Profile-এর প্রতিটির পাশে আলাদা Stop ও Resume Button থাকবে।

    Stop করলে শুধু ওই Profile-এর Queue ও Reminder বন্ধ হবে।
    Resume করলে ওই Profile-এর Pending Queue আবার চালু হবে।
    অন্য Profile-এর Queue, Schedule বা Reminder-এ কোনো প্রভাব পড়বে না।
    Stop করলে কোনো ভিডিও বা Caption মুছে যাবে না।
    Stop/Resume State Database-এ সংরক্ষিত থাকবে।
    App বা PC Restart হলেও আগের State ঠিক থাকবে।
    Resume করলে Stop থাকার সময়ের মিস হওয়া Reminder একসাথে পাঠাবে না।
    Profile অনুযায়ী Scheduler স্বাধীনভাবে কাজ করবে।
    Stop ও Resume Button-এর Status পরিষ্কারভাবে দেখাবে।

৩. আগের সব ফিচার অক্ষত রাখতে হবে

    সর্বোচ্চ ৪টি Facebook Profile।
    প্রতিটি Profile-এর আলাদা Video Queue।
    সর্বোচ্চ ৫০০ ভিডিও Import।
    SHA256 Duplicate Detection।
    Caption TXT Import।
    ৩০/৬০/১২০ মিনিট Interval।
    Sequential Scheduling।
    Pause, Resume, Stop, Skip, Manual Reschedule।
    Published ও Pending Management।
    Published হওয়ার পর পরবর্তী ভিডিওর Schedule পুনর্গণনা।
    SQLite Database।
    Backup ও Restore।
    Application Logs।
    Restart Recovery।
    ntfy Android Notification।
    Facebook Reels Composer খোলার বর্তমান ব্যবস্থা।

৪. Database ও নিরাপত্তা

    পুরোনো Database-এর কোনো তথ্য নষ্ট করা যাবে না।
    নতুন ফিচারের জন্য প্রয়োজন হলে নিরাপদ Database Migration করবে।
    Backup ও Restore-এ Title, Caption, Emoji, Hashtags, Queue এবং Profile-এর Stop/Resume State সংরক্ষিত থাকবে।
    Facebook Password সংরক্ষণ করবে না।
    Personal Profile-এ অননুমোদিত Auto-publishing যোগ করবে না।
    Facebook-এর নিয়মবহির্ভূত Bulk Upload বা Auto Publish করবে না।
    PC বন্ধ থাকলে Reminder কাজ করবে না—এটি পরিষ্কারভাবে দেখাবে।

৫. UI

    আগের UI যতটা সম্ভব একই রাখবে।
    Video Manager-এ ভিডিওর নাম, Optional Title এবং সম্পূর্ণ Caption একসাথে সুন্দরভাবে দেখাবে।
    প্রতিটি Profile-এর পাশে Stop ও Resume থাকবে।
    Running, Stopped ও Paused Status বোঝা যাবে।
    বাংলা ও Emoji ঠিকভাবে দেখাবে।

৬. পরীক্ষা

পরিবর্তনের পর পরীক্ষা করবে:

    Title ছাড়া ভিডিও Import।
    Title দিয়ে ভিডিও Import।
    Caption + Emoji + Hashtags Import।
    সম্পূর্ণ Caption দেখা ও Edit করা।
    দুটি Profile-এর আলাদা Queue।
    একটি Profile Stop করলে অন্যটি চলা।
    Resume করলে আগের Queue চালু হওয়া।
    App Restart ও PC Restart-এর পর State ঠিক থাকা।
    Backup ও Restore।
    পুরোনো সব ফিচার ঠিক থাকা।

৭. Final Delivery

    প্রথমে আমার দেওয়া বর্তমান মূল Python ফাইলটি পরীক্ষা করবে।
    পুরোনো কোড না বুঝে নতুন করে অ্যাপ বানাবে না।
    কোনো পুরোনো ফিচার বাদ দেবে না।
    কোনো Placeholder বা অসম্পূর্ণ কোড দেবে না।
    সম্পূর্ণ আপডেট করা fb_profile_reels_assistant.py ফাইল দেবে।
    Windows Python 3.14-এ চালানোর উপযোগী করবে।
    Syntax, Import, Database ও Runtime Error পরীক্ষা করবে।
    কোন পরীক্ষা বাস্তবে সফল হয়েছে এবং কোনটি আমাকে করতে হবে, স্পষ্ট করে জানাবে।
    শুধু কোডের অংশ নয়, সম্পূর্ণ রান করার উপযোগী ফাইল দেবে।

চূড়ান্ত লক্ষ্য: আগের অ্যাপের সব সুবিধা অক্ষত রেখে Optional Title, Caption + Emoji + Hashtags একসাথে Display এবং প্রতিটি Profile-এর স্বাধীন Stop/Resume ব্যবস্থা যোগ করা।

কাজ শুরু করার আগে বর্তমান ফাইল পরীক্ষা করবে। কোনো কিছু অস্পষ্ট হলে অনুমান করে পুরোনো ফিচার পরিবর্তন করবে না।
…

আপনার আগের কাজের ফাইলগুলো খুঁজে পেয়েছি। fb_profile_reels_assistant.py নামে আগের অ্যাপের Python ফাইল আছে। পাশাপাশি main(2).py নামের একটি পুরোনো ফাইলও পাওয়া গেছে।

আমি নতুন করে অ্যাপ বানাব না। আগে দুই ফাইলের কোড, ডেটাবেস কাঠামো, Queue ও Profile ব্যবস্থাপনা মিলিয়ে দেখব—যাতে ভুল ফাইলকে V1.0.0 ধরে পরিবর্তন না করি এবং পুরোনো ডেটা অক্ষত থাকে।

একটি সীমাবদ্ধতা: এই মুহূর্তে Python-এর Data Analysis সুবিধা দিয়ে চূড়ান্ত ফোল্ডারে ফাইল কপি করার কাজটি সম্পন্ন করা যায়নি। এটি আনুমানিক ২২ ঘণ্টা ৫ মিনিটের মধ্যে আবার পাওয়া যেতে পারে—তবে এটি নিশ্চিত সময় নয়।

তবে আপডেট করা সম্পূর্ণ Python ফাইলটি ইতিমধ্যে তৈরি এবং Syntax Check করা হয়েছে। নিচের লিংক থেকে সেটি নিতে পারবেন।

fb_profile_reels_assistant.py

Updated version 1.1.0 · Python source

আপডেট করা ফাইলটি ডাউনলোড করুন⁠
কী পরিবর্তন হয়েছে

    ভিডিও Import করলে Title ফাঁকা থাকবে; ফাইলের নাম Title হবে না।

    Title ও Caption আলাদাভাবে সংরক্ষিত।

    Caption-এর মধ্যে Emoji ও Hashtags একসঙ্গে থাকবে।

    Video Manager-এ Caption Preview এবং সম্পূর্ণ লেখা দেখার ব্যবস্থা।

    Caption ও Optional Title Edit/Save।

    TXT-এর ---END--- নিয়ম এবং ক্রমানুসারে Caption যুক্ত করা।

    প্রতিটি Profile-এর নিজস্ব Stop ও Resume Button।

    Stop/Resume State SQLite-এ সংরক্ষণ।

    Resume করলে পুরোনো মিস হওয়া Reminder একসঙ্গে পাঠানো হবে না।

    পুরোনো Hashtags ডেটা Caption-এ স্থানান্তরের নিরাপদ Migration।

    Backup/Restore-এ নতুন তথ্য ও Profile State সংরক্ষণ।

পরীক্ষার ফলাফল

PASS
 Python Syntax Check

PASS
 Database Migration ও পুনরায় Migration

PASS
 Title ফাঁকা রেখে Video Import

PASS
 বাংলা, Emoji ও একাধিক লাইনের TXT Caption Import

PASS
 SHA256 Duplicate Detection ও Profile Isolation

PASS
 Stop/Resume এবং মিস হওয়া Reminder পুনর্নির্ধারণ

PASS
 SQLite Backup/Restore পরীক্ষা

PASS
 Sequential Queue-এর পরবর্তী ভিডিও নির্ধারণ

যা এখনো বাস্তবে পরীক্ষা করা হয়নি: Windows-এর Tkinter GUI, Python 3.14.10-এ সরাসরি চালানো, Android ntfy Notification, Facebook Composer এবং আপনার আসল Database-এ Migration। পরীক্ষার পরিবেশে Python 3.13.5 ছিল; তাই 3.14.10-এ সফল বলে দাবি করছি না।
আপনার কম্পিউটারে আপডেট করার আগে

    অ্যাপ বন্ধ করুন।

    বর্তমান fb_profile_reels_assistant.py ফাইলটির একটি কপি রাখুন।

    data ফোল্ডারসহ পুরো প্রজেক্টের একটি Backup নিন—বিশেষ করে data\reels_assistant.db।

    ডাউনলোড করা ফাইলটি আগের Python ফাইলের জায়গায় বসান।

    data, backups, logs ও config ফোল্ডার মুছবেন না।

আপনার আসল Database আমার কাছে নেই, তাই সেটির তথ্য অক্ষত আছে বলে এখনই নিশ্চিত করতে পারছি না। নতুন কোডটি পুরোনো ডেটা রেখে প্রয়োজনীয় Schema Migration করার জন্য তৈরি করা হয়েছে।

পরবর্তী ধাপ: আপনার Windows-এ আপডেট করা ফাইলটি চালিয়ে কোনো Error হলে সম্পূর্ণ CMD Output বা Screenshot পাঠাবেন।
fb_profile_reels_assistant.pyCode


    def _startup_command(self):
        return f'"{sys.executable}" "{Path(__file__).resolve()}"'

    def enable_startup(self):
        if os.name != "nt":
            messagebox.showwarning("Windows Startup", "এই সুবিধাটি Windows-এর জন্য।")
            return
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\\Microsoft\\Windows\\CurrentVersion\\Run", 0, winreg.KEY_SET_VALUE)
            winreg.SetValueEx(key, "FBProfileReelsAssistant", 0, winreg.REG_SZ, self._startup_command())
            winreg.CloseKey(key)
            self.config_data["startup_enabled"] = True
            self.save_config()
            messagebox.showinfo("Startup", "Windows Startup-এ যুক্ত হয়েছে।")
        except Exception as exc:
            messagebox.showerror("Startup", str(exc))

    def disable_startup(self):
        if os.name != "nt":
            return
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\\Microsoft\\Windows\\CurrentVersion\\Run", 0, winreg.KEY_SET_VALUE)
            try:
                winreg.DeleteValue(key, "FBProfileReelsAssistant")
            except FileNotFoundError:
                pass
            winreg.CloseKey(key)
            self.config_data["startup_enabled"] = False
            self.save_config()
            messagebox.showinfo("Startup", "Windows Startup থেকে সরানো হয়েছে।")
        except Exception as exc:
            messagebox.showerror("Startup", str(exc))

    def show_report(self, period):
        if period == "day":
            start = datetime.now().date().isoformat()
            title = f"Daily Report — {start}"
            condition = "date(created_at)=?"
            param = start
        else:
            start = datetime.now().strftime("%Y-%m")
            title = f"Monthly Report — {start}"
            condition = "strftime('%Y-%m',created_at)=?"
            param = start
        counts = self.db.rows(
            f"SELECT status,COUNT(*) n FROM videos WHERE profile_id=? AND {condition} GROUP BY status",
            (self.current_profile_id, param),
        )
        failed = self.db.rows(
            f"SELECT COUNT(*) n FROM events WHERE profile_id=? AND event_type='NotificationFailed' AND {condition}",
            (self.current_profile_id, param),
        )[0]["n"]
        lines = [title, "=" * 55, f"Profile: {self.active_profile()['name']}", ""]
        data = {r["status"]: r["n"] for r in counts}
        lines += [
            f"Total records created in period: {sum(data.values())}",
            f"Published: {data.get('Published', 0)}",
            f"Pending: {data.get('Pending', 0)}",
            f"Skipped: {data.get('Skipped', 0)}",
            f"Failed Notifications: {failed}",
            "",
            "Note: Video totals above count records created in the selected period."
        ]
        self.report_text.delete("1.0", "end")
        self.report_text.insert("1.0", "\n".join(lines))

    def export_report(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")], initialfile="reels_report.csv")
        if not path:
            return
        import csv
        try:
            rows = self.db.rows("SELECT id,file_path,title,caption,status,scheduled_at,published_at,notification_error FROM videos WHERE profile_id=? ORDER BY id", (self.current_profile_id,))
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["Video ID", "Video File", "Title", "Caption", "Status", "Scheduled At", "Published At", "Notification Error"])
                for row in rows:
                    writer.writerow(list(row))
            messagebox.showinfo("Export", f"CSV export হয়েছে:\n{path}")
        except OSError as exc:
            messagebox.showerror("Export failed", str(exc))

    def on_close(self):
        self._closing = True
        try:
            self.save_config()
            self.db.close()
        except Exception:
            log.exception("Error during shutdown")
        self.destroy()


def main():
    try:
        app = ReelsAssistant()
        app.mainloop()
    except Exception:
        log.exception("Fatal application error")
        try:
            messagebox.showerror("Startup Error", f"Application চালু করা যায়নি।\nLog দেখুন: {LOG_DIR / 'application.log'}")
        except Exception:
            pass
        raise


if __name__ == "__main__":
    main()

