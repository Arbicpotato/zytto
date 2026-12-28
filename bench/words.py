"""Does GLiNER tell names from ordinary words in the names of files? In Referto_Visentin.pdf no sentence helps it.

    uv run --group bench python -m bench.words

Zytto has no list of words: these only measure the model. The limit WORD in zytto/detectors.py was set with the first two
lists, so only the last two say how good it is. After a change of the questions or the limit, write new ones for them."""
import time

from zytto.detectors import WORD, Gliner

SET_NAMES = """
Visentin Zorzan Pavanello Brugnaro Scarpellin Rossi Bianchi Conti Marino Costa Villa Ferrari Bruno Leone Serra Riva Gallo Fontana Monti Smith Baker Cook Price Grant Page Young
Carter Mills Woods Kowalczyk Nowak Zielinski Müller Schneider Fischer Weber Becker Wagner Dubois Lefebvre Moreau Garcia Navarro Iglesias Delgado Okonkwo Nakamura Nguyen Haddad
Novotny Horvat Popescu Lindqvist Andersen Marco Giulia Elena Dario Úrsula Tonello Zambon Furlan Schiavon Boscolo Trevisan Carraro Marangoni Esposito Caputo Barbieri Pellegrini
Sartori Ferraro Mancini Martini Basile Vitale Longo Leoni Messina Palermo Romano Colombo Pastore Sacco Hughes Turner Parker Cooper Walker Hunter Bishop Stone Rivers Banks Bell Rose
Knight Marsh Wood Hill Brown White Wisniewski Kaminski Schulz Hoffmann Zimmermann Krause Lambert Girard Roussel Herrera Castillo Ortega Ferreira Oliveira Yilmaz Kovacs Svoboda
Ivanov Petrenko Tanaka Suzuki Chen Singh Sharma Adeyemi Mensah Rahman Hansen Virtanen Jansen Chiara Luca Matilde Tommaso Beatrice Emily Oliver Hannah Jakub Zofia Luminex Nortek
Zahra Brembotec Telmira Bortolotti Cavallin Dalla Favaretto Gasparini Lazzarin Meneghetti Nardi Orlando Piva Quaglia Rigon Simionato Tosato Urbani Valente Zanella Amato Bernardi
Cattaneo Donati Fabbri Galli Guerra Lombardi Neri Parisi Ricci Santoro Testa Vitali Fiore Croce Forte Bassi Archer Barber Carpenter Dean Fox Gardner Harper Judge King Lane Mason
Nash Porter Reed Shepherd Taylor Ward West Lewandowski Dvorak Nemeth Papadopoulos Ionescu Schmitz Vogel Koch Richter Petit Leroy Blanc Santos Pereira Ramos Molina Cruz Kaya Demir
Kim Park Wang Patel Khan Mbeki Nilsson Korhonen Francesca Ginevra Pietro Sofia George Charlotte Liam Katarzyna Diego Vexmora Quintarel Oldfarm Brisotech
""".split()
SET_WORDS = """
Referto Radiografia Fattura Ricevuta Contratto Preventivo Bolletta Certificato Ginocchio Addome Esami Sangue Dimissione Lettera Verbale Bilancio Planimetria Allegato Scansione
Documento Consenso Informato Invoice Receipt Report Statement Agreement Resume Budget Notes Meeting Screenshot Banner Requirements Changelog Summary Discharge Insurance Tax
Schedule Draft Final Rechnung Vertrag Befund Lebenslauf Angebot Bescheinigung Facture Devis Ordonnance Courrier Factura Informe Presupuesto Recibo Solicitud Faktura Umowa
Zaświadczenie Rachunek Smlouva Risonanza Magnetica Cardiologica Visura Catastale Estratto Conto Bonifico Busta Paga Dichiarazione Redditi Polizza Assicurazione Perizia Delega
Ricorso Sentenza Curriculum Presentazione Relazione Annuale Modulo Iscrizione Vaccinazione Elettrocardiogramma Emocromo Torace Spalla Prescrizione Appuntamento Completa Firmato
Definitivo Bozza Copia Elenco Tabella Contract Payslip Certificate Manual Guide Proposal Balance Payment Referral Radiology Prescription Minutes Overview Template Backup Archive
Export Dataset Signature Appendix Cover Letter Medical Records Annual Quarterly Lieferschein Kündigung Zeugnis Mietvertrag Steuerbescheid Quittung Attestation Bulletin Salaire
Relevé Contrato Nómina Certificado Receta Historia Umowy Wniosek Protokół Tomografia Mammografia Colonscopia Ricovero Anamnesi Analisi Urine Farmaci Fisioterapia Ricetta Ortopedica
Neurologica Prenotazione Riepilogo Spese Condominio Affitto Mutuo Scontrino Ordine Offerta Verifica Collaudo Progetto Preliminare Autorizzazione Privacy Tessera Sanitaria Patente
Passaporto Identità Pensione Contributi Bilanci Fornitori Clienti Listino Regolamento Istruzioni Diagnosis Treatment Bloodwork Vaccination Appointment License Application Request
Order Quote Delivery Shipping Warranty Lease Mortgage Transcript Assignment Lecture Syllabus Roadmap Specification Release Installation Configuration Performance Questionnaire
Antrag Gutachten Überweisung Rezept Anleitung Protokoll Bilan Avenant Quittance Bordereau Resumen Nota Albarán Escritura Oferta Zamówienie Pełnomocnictwo Sprawozdanie Clinica
Vaccinale Tetano Piano Terapeutico Holter Pressorio Riposo Istologico Cartella Fronte Retro Diario Ticket Ospedale Dermatologia
""".split()
NEW_NAMES = """
Agostini Baldan Callegari Danieli Fanton Grigoletto Lorenzon Mazzon Nicoletti Olivieri Pasqualin Rampazzo Stefani Toniolo Vianello Zago Bosco Campana Corti Ferro Leone Mari
Molinari Prato Sala Spina Torre Valle Volpe Zucca Abbott Chapman Fisher Goodman Hope Long Miller Potter Sharp Swift Winters Young Ashworth Pemberton Wojcik Mazur Cerny Szabo
Constantinou Dumitru Bauer Klein Lang Neumann Roche Fabre Fuentes Rivera Vega Aydin Lee Zhang Gupta Hussain Owusu Eriksson Nieminen Bakker Alessia Riccardo Camilla Edoardo Noemi
Amelia Jack Lucas Ines Agnieszka Corvex Pellimar Northbridge Tresoldi Vandemar
""".split()
NEW_WORDS = """
Endoscopia Doppler Glicemia Colesterolo Allergie Intolleranze Tiroide Prostata Gravidanza Pediatra Cardiologo Impegnativa Esenzione Ricoveri Refertazione Densitometria Audiometria
Locazione Registro Utenze Gas Luce Telefono Ristrutturazione Capitolato Computo Metrico Asseverazione Successione Testamento Donazione Procura Statuto Fideiussione Sollecito
Rimborso Trasferta Ferie Permessi Presenze Endoscopy Allergies Pregnancy Refund Reminder Timesheet Holiday Expenses Travel Itinerary Ticket Booking Blueprint Inspection Compliance
Audit Forecast Inventory Catalogue Brochure Newsletter Survey Feedback Impfung Röntgen Krankenhaus Mahnung Gehalt Urlaub Vaccin Hôpital Loyer Radiografía Vacuna Hospital Alquiler
Szczepienie Umowa
""".split()


def main() -> None:
    judge = Gliner()
    for title, names, words in (("limit set with", SET_NAMES, SET_WORDS), ("new", NEW_NAMES, NEW_WORDS)):
        start = time.monotonic()
        score = dict(zip(names + words, judge.name_scores(names + words)))
        missed = [n for n in names if score[n] < WORD]
        print(f"{title:15} names hidden {len(names) - len(missed)} of {len(names)}, missed: {', '.join(missed) or 'none'} | "
              f"ordinary words that stay visible {sum(score[w] < WORD for w in words)} of {len(words)} | {1000 * (time.monotonic() - start) / len(score):.0f} ms a word")


if __name__ == "__main__":
    main()
