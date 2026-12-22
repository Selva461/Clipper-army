"""Cannae, 216 BC: narration + visual plan for the Emperors at War long-form sample.

Facts follow Polybius, Histories book 3 (3.11, 3.56, 3.106-118) and Livy, book 22 (22.44-22.61)
and 23.12. Where the two disagree, the narration names both.

Each segment = (visual, text). The visual runs for exactly as long as its narration.
Visual kinds:
  ("chapter", title)                 chapter card
  ("map", view, layers)              animated map; view = (lon, lat, km_width) start->end
  ("battle", phase)                  animated formation diagram of the battlefield
  ("quote", text, source)            parchment card with a paraphrase and its source
"""

TITLE = "Rome Sent 86,000 Men to Crush Hannibal — Until He Let Them Win the Middle"

# Views: (lon, lat, width_km)
MED = (9.0, 40.5, 2900)
ITALY = (12.8, 42.0, 1250)
SOUTH = (15.6, 41.4, 420)
CANNAE = (16.13, 41.31, 60)

SEGMENTS = [
    # ---------------- COLD OPEN ----------------
    (("battle", "coldopen"),
     "The second of August, two hundred and sixteen B C. A dusty plain beside a river in the south of Italy. "
     "Eighty thousand Roman foot soldiers are packed into a block so deep that most of them cannot see the enemy. "
     "And they are winning. The line in front of them is giving way. Step by step, it bends backwards. "
     "The Romans push harder. They can feel the enemy breaking."),
    (("battle", "coldopen_trap"),
     "What they cannot see is what is happening at the edges of the field. "
     "On both sides of them, columns of heavy African infantry are standing still, waiting. "
     "Behind them, enemy horsemen are coming back from a fight the Romans have already lost. "
     "Within a few hours, the largest army Rome had ever put into a single battle will be surrounded on every side, "
     "and tens of thousands of its men will be dead."),
    (("map", ITALY, ["title_cannae"]),
     "The man who planned it was about thirty years old, a long way from home, and outnumbered almost two to one. "
     "His name was Hannibal Barca. This is the story of the battle of Cannae, "
     "and of how a general let his enemy win the middle of the field so that he could take everything else."),

    # ---------------- 1. THE OATH ----------------
    (("chapter", "Chapter 1: The oath"), ""),
    (("map", MED, ["carthage", "rome", "first_war"]),
     "To understand Cannae, go back fifty years, to a war Rome and Carthage had already fought. "
     "Carthage was a trading city on the coast of North Africa, in what is now Tunisia. "
     "Its fleets ran the western Mediterranean. Rome was a land power that had just finished conquering Italy. "
     "Between them sat the island of Sicily, and in two hundred and sixty four B C they went to war over it."),
    (("map", MED, ["carthage", "rome", "sicily_lost"]),
     "That first war lasted twenty three years. Rome built fleets from nothing, lost whole fleets to storms, and built them again. "
     "In the end Carthage gave up Sicily and paid a huge indemnity. A few years later, while Carthage was busy with a revolt, "
     "Rome took Sardinia and Corsica as well."),
    (("map", MED, ["carthage", "spain_barcid", "hamilcar"]),
     "One Carthaginian commander, Hamilcar Barca, never accepted the defeat. "
     "He took an army to Spain to build Carthage a new empire there, with silver mines, soldiers and money. "
     "Polybius, a Greek historian who wrote about seventy years after Cannae and who spoke to men who had been there, "
     "tells a story about Hamilcar's son."),
    (("quote", "Before leaving for Spain, Hamilcar led his nine year old son to the altar and made him swear never to be a friend of Rome.",
      "after Polybius, Histories 3.11"),
     "Before the army sailed, Hamilcar offered a sacrifice. He asked his nine year old son whether he wanted to come to Spain. "
     "The boy said yes. Hamilcar took him by the hand, led him to the altar, and made him swear that he would never be a friend to Rome. "
     "Polybius says Hannibal told this story himself, many years later, at the court of a foreign king."),
    (("map", MED, ["spain_barcid", "new_carthage", "saguntum"]),
     "Hamilcar died in Spain. His son in law Hasdrubal took over and founded a new capital on the coast, New Carthage, "
     "today's Cartagena. When Hasdrubal was murdered in two hundred and twenty one, the army chose Hannibal, then about twenty five. "
     "Two years later he besieged Saguntum, a Spanish town that had placed itself under Rome's protection. "
     "It fell after eight months. Rome declared war."),

    # ---------------- 2. OVER THE ALPS ----------------
    (("chapter", "Chapter 2: Over the Alps"), ""),
    (("map", MED, ["rome_plan"]),
     "Rome expected to fight this war on its own terms. One consul would take an army to Spain. "
     "The other would gather a fleet in Sicily and sail for Africa. Rome controlled the sea. "
     "There was no reason to think the war would ever come to Italy."),
    (("map", MED, ["route_alps"]),
     "Hannibal did something no one expected. In the spring of two hundred and eighteen he marched out of New Carthage "
     "and went north, by land. He crossed the Ebro, fought his way over the Pyrenees, and reached the river Rhone in southern Gaul, "
     "where he got his army and his war elephants across on rafts while hostile tribes waited on the far bank."),
    (("map", ITALY, ["route_alps_zoom"]),
     "Then came the Alps, late in the year, with snow already on the passes. Nobody today agrees on which pass he used. "
     "Mountain tribes ambushed the columns. Pack animals and men slid off icy paths. "
     "Polybius says the crossing took fifteen days."),
    (("map", ITALY, ["route_alps_zoom", "army_count"]),
     "When Hannibal came down into the plains of northern Italy, Polybius gives his army as twenty thousand infantry and six thousand cavalry. "
     "He had left Spain with far more. He was now in the enemy's own country, with no fleet behind him, "
     "no supply line, and no way home except through Rome."),

    # ---------------- 3. TREBIA AND TRASIMENE ----------------
    (("chapter", "Chapter 3: Two warnings"), ""),
    (("map", ITALY, ["trebia"]),
     "Rome recalled its armies and came at him. In December, beside the river Trebia, the consul Sempronius led his men "
     "across the freezing river before breakfast to attack. Hannibal's men had eaten and rubbed themselves with oil by their fires. "
     "His brother Mago was hidden with two thousand men in a stream bed. When the Romans were fully engaged, Mago came out behind them."),
    (("map", ITALY, ["trebia", "gauls_join"]),
     "Most of the Roman army was destroyed. About ten thousand Romans cut their way through the centre and escaped, but the rest were killed or scattered. "
     "After the battle, the Gallic tribes of northern Italy, who had been conquered by Rome only a few years earlier, began to join Hannibal in large numbers."),
    (("map", ITALY, ["trebia", "trasimene"]),
     "The next spring, Hannibal crossed the Apennines through flooded marshes, where he lost the sight of one eye to infection. "
     "The consul Flaminius chased him south. On a misty June morning, Flaminius marched his army along the narrow shore of Lake Trasimene, "
     "between the water and the hills. Hannibal's whole army was waiting in those hills."),
    (("map", ITALY, ["trebia", "trasimene_hit"]),
     "The Romans were attacked in marching column, with no room to form a line. Around fifteen thousand were killed, including Flaminius himself. "
     "Many drowned trying to escape into the lake. In two years, Hannibal had destroyed two Roman armies by getting them to fight "
     "on ground he had chosen, at a moment he had chosen."),

    # ---------------- 4. THE DELAYER ----------------
    (("chapter", "Chapter 4: The Delayer"), ""),
    (("map", ITALY, ["rome", "fabius_shadow"]),
     "Rome did something it only did in emergencies. It appointed a dictator, Quintus Fabius Maximus. "
     "Fabius had a simple idea. Do not fight Hannibal in open battle. Follow him. Stay on the high ground. "
     "Cut off his foragers, burn the food in his path, and let hunger and time wear his army down."),
    (("map", ITALY, ["rome", "fabius_shadow", "hannibal_raids"]),
     "It worked, slowly. And it was hated. Romans watched Hannibal burn their farms while their own army stood on the hills and did nothing. "
     "They gave Fabius a nickname, Cunctator, the Delayer. It was meant as an insult. "
     "When his six months as dictator ended, the voters wanted a general who would finish the war in one blow."),

    # ---------------- 5. TWO CONSULS ----------------
    (("chapter", "Chapter 5: The biggest army in Roman history"), ""),
    (("map", ITALY, ["rome", "consuls"]),
     "For the year two hundred and sixteen, Rome elected two consuls. Lucius Aemilius Paullus was an experienced commander from an old noble family. "
     "Gaius Terentius Varro was a newer man, popular with the voters, and our sources, who are friendly to Paullus, paint him as the hot head who wanted battle at once. "
     "How fair that is, we cannot know."),
    (("map", ITALY, ["rome", "eight_legions"]),
     "What we do know is what the Senate decided. Rome raised eight legions, and its Italian allies matched them. "
     "Polybius says the combined army had about eighty thousand infantry and more than six thousand cavalry. "
     "Rome had never put so many men into a single field army. The two consuls would share command, and by custom they took turns, one day each."),
    (("map", SOUTH, ["cannae_depot"]),
     "Hannibal, meanwhile, had moved south into Apulia, on the Adriatic side of Italy, and seized the Roman supply depot at a small hill town called Cannae, "
     "beside the river Aufidus, today the Ofanto. The grain stored there fed his army. Taking it also put him on wide, flat ground, "
     "the kind of country where his cavalry could do the most damage."),
    (("map", SOUTH, ["cannae_depot", "romans_arrive"]),
     "The Roman army followed and made camp nearby. There were skirmishes for several days. Hannibal had about forty thousand infantry and ten thousand cavalry. "
     "He was outnumbered in foot soldiers by two to one. But he had far more horsemen, and he had picked the field."),

    # ---------------- 6. THE FIELD ----------------
    (("chapter", "Chapter 6: The field by the river"), ""),
    (("map", CANNAE, ["field"]),
     "On the morning of the battle it was Varro's day to command. He led the army across the Aufidus and drew it up facing south, "
     "with the river protecting his right flank. Hannibal crossed too, and formed up facing them. "
     "Livy adds a detail: a hot wind from the south east, the locals called it the Volturnus, blew dust into the Romans' faces all day."),
    (("battle", "deploy_rome"),
     "Look at how the Romans formed up. Normally a legion spread its maniples across a wide front. That day, Polybius says, "
     "the maniples were packed closer together than usual and the formation was made many times deeper than it was wide. "
     "The plan was obvious. Use the sheer weight of eighty thousand men to smash straight through the enemy's centre."),
    (("battle", "deploy_rome_cav"),
     "On the Roman right, squeezed between the infantry and the river, were the Roman citizen cavalry, under Paullus. "
     "On the Roman left, on the open side, were the allied cavalry, under Varro."),

    # ---------------- 7. THE CRESCENT ----------------
    (("chapter", "Chapter 7: The crescent"), ""),
    (("battle", "deploy_carthage"),
     "Hannibal's line looked very different. In the centre he placed his Gallic and Spanish infantry, the troops he could most afford to lose. "
     "But instead of a straight line, he pushed the middle forward, into a curve that bulged out towards the Romans, like a crescent moon."),
    (("battle", "deploy_africans"),
     "At each end of that crescent, set back and almost out of sight, stood his best infantry, veterans from Africa. "
     "Polybius says they were armed with Roman equipment taken from the dead at Trebia and Trasimene. From a distance, they could be mistaken for Romans."),
    (("battle", "deploy_carthage_cav"),
     "On his left, facing the Roman cavalry by the river, Hannibal put his heavy Spanish and Gallic horsemen under an officer named Hasdrubal. "
     "On his right, facing the allied cavalry, he put the Numidians, light horsemen from North Africa who fought with javelins and never stood still. "
     "Hannibal himself and his brother Mago took their place in the middle, with the crescent, where the danger was greatest."),
    (("quote", "The Romans had a plan: break the centre. Hannibal had a plan for what would happen when they did.",
      "Summary: the two battle plans (deployments per Polybius 3.113-114)"),
     "So the Romans had one plan, to break the centre. Hannibal's plan was built around what would happen when they did."),

    # ---------------- 8. THE CAVALRY ----------------
    (("chapter", "Chapter 8: The fight by the river"), ""),
    (("battle", "cav_clash"),
     "The battle began with skirmishers, light troops throwing javelins and stones between the lines. "
     "Then, on the side nearest the river, Hasdrubal's heavy cavalry charged the Roman horsemen. "
     "There was no room to wheel or manoeuvre. Polybius says the fighting there was savage. Men dismounted and fought on foot, grappling with each other."),
    (("battle", "cav_rout"),
     "The Roman cavalry were outnumbered and pinned against the river. They broke. Most were cut down as they tried to escape along the bank. "
     "Livy says Paullus had already been hit by a sling stone early in the battle. And Hasdrubal did something many cavalry commanders could not do. He did not let his men chase the survivors off the field. "
     "He rallied them."),
    (("battle", "cav_ride"),
     "Then he led them right around the back of the Roman army, to the far side of the field, where the Numidians were skirmishing with Varro's allied cavalry. "
     "When the allied horsemen saw Hasdrubal's squadrons coming at them from behind, they turned and fled. "
     "Hasdrubal left the Numidians to hunt them down, and turned his heavy cavalry around once more."),

    # ---------------- 9. THE CENTRE BENDS ----------------
    (("chapter", "Chapter 9: The centre bends"), ""),
    (("battle", "center_push"),
     "In the middle, the great Roman infantry block had finally met the crescent. The Gauls and Spaniards fought hard, but they were outnumbered, "
     "and the Roman column kept coming. The bulge in Hannibal's line was pushed flat. Then it was pushed further. "
     "The crescent that had curved out towards the Romans was now curving in, away from them."),
    (("battle", "center_sag"),
     "This is the moment from the start of our story. To the Romans, it felt like victory. The enemy centre was retreating. "
     "So they pressed forward, and as they pushed into the hollow, the men on the outside of the column crowded inwards, towards the fighting. "
     "The Roman formation got narrower, and deeper, and more tightly packed. Thousands of men were now in a space where they could barely lift their shields."),
    (("battle", "center_sag_hold"),
     "And the crescent did not break. That is the part of the plan that could have gone wrong. If the Gauls and Spaniards had run, "
     "the Roman column would have burst straight through and Hannibal's army would have been cut in two. "
     "They gave ground slowly, and they held, with Hannibal and Mago in the line among them."),

    # ---------------- 10. THE TRAP ----------------
    (("chapter", "Chapter 10: The trap closes"), ""),
    (("battle", "africans_turn"),
     "Now the Roman column had marched itself deep into the hollow, past the two blocks of African veterans waiting at either end. "
     "On a signal, the Africans turned inwards and charged straight into both flanks of the Roman mass."),
    (("battle", "rear_charge"),
     "And at the back, Hasdrubal's cavalry arrived. They hit the rear of the Roman army, the last open side. "
     "In a few hours, the attacking army had become a surrounded one. Eighty thousand men were trapped inside a ring of perhaps forty thousand."),
    (("battle", "encircled"),
     "Roman soldiers on the inside of that mass could not reach the enemy at all. They could only wait while the edges were cut away. "
     "The sources describe the killing going on until dark."),
    (("quote", "Lentulus offered the wounded consul his horse. Paullus refused, and told him to ride to Rome and warn the Senate.",
      "after Livy 22.49"),
     "Livy tells how a military tribune, Gnaeus Lentulus, found Aemilius Paullus sitting on a rock, covered in blood, and offered him his horse. "
     "Paullus refused. He told Lentulus to ride to Rome and tell the Senate to fortify the city. Then he stayed with his men, and was killed. "
     "Varro, the other consul, escaped with a few horsemen to the town of Venusia."),

    # ---------------- 11. THE COUNT ----------------
    (("chapter", "Chapter 11: The count"), ""),
    (("map", CANNAE, ["field", "losses"]),
     "How many died? Polybius says seventy thousand Romans and allies were killed and about ten thousand captured. "
     "Livy gives a lower figure, forty five thousand five hundred infantry and two thousand seven hundred cavalry killed. "
     "Even the lower number makes Cannae one of the bloodiest single days of fighting in the ancient world."),
    (("map", CANNAE, ["field", "losses", "carthage_losses"]),
     "Hannibal's losses were about five thousand seven hundred men, according to Polybius, most of them Gauls from the centre of the crescent, "
     "the men who had been asked to bend without breaking. Among the Roman dead were Paullus, the previous year's consul Gnaeus Servilius, "
     "two quaestors, twenty nine military tribunes, and some eighty men of senatorial rank."),
    (("quote", "You know how to win a victory, Hannibal. You do not know how to use one.",
      "Maharbal to Hannibal, after Livy 22.51"),
     "Livy says Hannibal's cavalry commander, Maharbal, urged him to march on Rome at once. When Hannibal hesitated, Maharbal told him: "
     "you know how to win a victory, Hannibal, you do not know how to use one. Historians still argue about whether an army with no siege engines, "
     "more than three hundred kilometres from Rome, could ever have taken it."),
    (("map", MED, ["rings"]),
     "Livy has one more image. Hannibal sent his brother Mago home to Carthage with the news, and Mago poured out on the floor of the Carthaginian senate house "
     "a heap of gold rings taken from the fingers of dead Roman nobles. Some, Livy says, claimed they filled more than three measures."),

    # ---------------- 12. ROME DOES NOT BREAK ----------------
    (("chapter", "Chapter 12: The city that would not break"), ""),
    (("map", ITALY, ["defections"]),
     "After Cannae, much of southern Italy went over to Hannibal, including Capua, the second city of Italy. By any normal rule of ancient war, "
     "Rome should now have asked for terms. Hannibal sent envoys to discuss the ransom of the Roman prisoners. "
     "The Senate refused to ransom them, and refused to talk peace at all."),
    (("map", ITALY, ["defections", "fabius_shadow"]),
     "Rome went back to the strategy it had mocked. It avoided another great battle with Hannibal in Italy and fought him slowly, town by town, for more than a decade. "
     "The insult Cunctator, the Delayer, became a title of honour for Fabius."),
    (("map", MED, ["zama"]),
     "The survivors of Cannae were sent to Sicily in disgrace, forbidden to come home until the war was won. "
     "Twelve years later, a young Roman commander who, Livy says, had himself escaped from Cannae as a military tribune, took the war to Africa. "
     "His name was Publius Cornelius Scipio. In two hundred and two B C, at Zama, he defeated Hannibal, and the men of the Cannae legions fought in his army."),
    (("battle", "coldopen"),
     "Hannibal won the battle of Cannae by doing what every instinct of a general says not to do. "
     "He let the strongest enemy army in the world win the middle of the field. He gave them the ground they wanted, "
     "one step at a time, until the ground they had won became the trap that held them."),
    (("map", ITALY, ["title_cannae"]),
     "And Rome lost the battle of Cannae and won the war, because it refused to accept that it had been beaten. "
     "Next time on Emperors at War: how Scipio learned the lesson of Cannae, and used it against the man who taught it. "
     "Subscribe so you don't miss it."),
]
